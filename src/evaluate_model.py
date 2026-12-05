"""Sprint 4: Calibration, threshold optimization, held-out test evaluation,
error analysis, and versioned model packaging (RET-024 through RET-028).

Strict evaluation order:
1. Measure probability calibration (Brier score + ECE) on val.csv.
2. Test Platt (sigmoid) calibration fitted on train.csv CV only vs raw probabilities.
3. Optimize decision threshold on val.csv using asymmetric telecom retention costs.
4. Select champion model using val.csv + CV + operational complexity.
5. Evaluate the approved champion ONCE on held-out test.csv.
6. Perform segment & fairness error analysis and package artifacts/retainai_model_v1.joblib.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline

from src.preprocessing import RAW_FEATURE_COLUMNS


PROCESSED_DIR = Path("data/processed")
CANDIDATES_DIR = Path("artifacts/candidates")
ARTIFACTS_DIR = Path("artifacts")
REPORTS_DIR = Path("reports")
FIGURES_DIR = Path("reports/figures")

# Business cost assumptions (documented in RET-025):
# - False Negative (missed churner): $300 lost net CLV / replacement impact
# - False Positive (unnecessary retention offer): $50 outreach + incentive cost
COST_FN = 300.0
COST_FP = 50.0
MODEL_VERSION = "1.0.0"


def load_splits() -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Load train, val, and test splits."""
    train_df = pd.read_csv(PROCESSED_DIR / "train.csv")
    val_df = pd.read_csv(PROCESSED_DIR / "val.csv")
    test_df = pd.read_csv(PROCESSED_DIR / "test.csv")
    return (
        train_df[RAW_FEATURE_COLUMNS],
        train_df["target"],
        val_df[RAW_FEATURE_COLUMNS],
        val_df["target"],
        test_df[RAW_FEATURE_COLUMNS],
        test_df["target"],
    )


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) across uniform probability bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (y_prob >= lo) & (y_prob < hi if hi < 1.0 else y_prob <= hi)
        if np.any(mask):
            acc = float(np.mean(y_true[mask]))
            conf = float(np.mean(y_prob[mask]))
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return float(ece)


def evaluate_at_threshold(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> Dict[str, Any]:
    """Evaluate classification metrics and business cost at a given probability threshold."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    total_cost = float(fn * COST_FN + fp * COST_FP)
    return {
        "threshold": round(float(threshold), 3),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "ece": round(expected_calibration_error(y_true, y_prob), 4),
        "tp": int(tp),
        "fp": int(fp),
        "tn": int(tn),
        "fn": int(fn),
        "business_cost": round(total_cost, 2),
    }


def find_optimal_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> Tuple[float, pd.DataFrame]:
    """Sweep thresholds [0.10, 0.90] on val set to minimize expected business cost."""
    thresholds = np.round(np.arange(0.10, 0.905, 0.01), 2)
    rows = [evaluate_at_threshold(y_true, y_prob, t) for t in thresholds]
    sweep_df = pd.DataFrame(rows)
    best_idx = int(sweep_df["business_cost"].idxmin())
    best_threshold = float(sweep_df.loc[best_idx, "threshold"])
    return best_threshold, sweep_df


def run_sprint4() -> None:
    """Execute Sprint 4 calibration, selection, held-out test eval, and packaging."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    X_train, y_train, X_val, y_val, X_test, y_test = load_splits()
    y_val_arr = y_val.to_numpy()
    y_test_arr = y_test.to_numpy()

    candidate_names = [
        "RET-018_LogReg_Default",
        "RET-022_LogReg_Tuned",
        "RET-022_RandomForest_Tuned",
        "RET-022_XGBoost_Tuned",
    ]
    candidates: Dict[str, Pipeline] = {
        name: joblib.load(CANDIDATES_DIR / f"{name}.joblib") for name in candidate_names
    }

    # Add sigmoid-calibrated XGBoost (fitted via 5-fold CV on X_train ONLY, never touching val/test)
    xgb_base = joblib.load(CANDIDATES_DIR / "RET-022_XGBoost_Tuned.joblib")
    xgb_calibrated = CalibratedClassifierCV(estimator=xgb_base, method="sigmoid", cv=5)
    xgb_calibrated.fit(X_train, y_train)
    candidates["RET-025_XGBoost_SigmoidCalibrated"] = xgb_calibrated

    # Step 1 & 2: Compare all candidates on val.csv (default 0.50 vs cost-optimal threshold)
    val_comparisons: List[Dict[str, Any]] = []
    val_probs_map: Dict[str, np.ndarray] = {}
    sweep_map: Dict[str, pd.DataFrame] = {}

    for name, model in candidates.items():
        prob = model.predict_proba(X_val)[:, 1]
        val_probs_map[name] = prob
        at_default = evaluate_at_threshold(y_val_arr, prob, 0.50)
        best_t, sweep_df = find_optimal_threshold(y_val_arr, prob)
        sweep_map[name] = sweep_df
        at_opt = evaluate_at_threshold(y_val_arr, prob, best_t)
        val_comparisons.append(
            {
                "candidate": name,
                "val_roc_auc": at_default["roc_auc"],
                "val_pr_auc": at_default["pr_auc"],
                "val_brier": at_default["brier_score"],
                "val_ece": at_default["ece"],
                "default_recall": at_default["recall"],
                "default_cost": at_default["business_cost"],
                "opt_threshold": best_t,
                "opt_recall": at_opt["recall"],
                "opt_precision": at_opt["precision"],
                "opt_f1": at_opt["f1"],
                "opt_cost": at_opt["business_cost"],
            }
        )

    comp_df = pd.DataFrame(val_comparisons).sort_values(
        by=["val_roc_auc", "val_brier"], ascending=[False, True]
    )
    print("\n=== RET-025 / RET-027: Validation Calibration & Threshold Comparison ===")
    print(comp_df.to_string(index=False))

    # Plot 5: Calibration curves on val.csv
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.plot([0, 1], [0, 1], "k--", label="Perfectly Calibrated")
    for name in [
        "RET-018_LogReg_Default",
        "RET-022_RandomForest_Tuned",
        "RET-022_XGBoost_Tuned",
        "RET-025_XGBoost_SigmoidCalibrated",
    ]:
        prob_true, prob_pred = calibration_curve(y_val_arr, val_probs_map[name], n_bins=10, strategy="uniform")
        brier = brier_score_loss(y_val_arr, val_probs_map[name])
        ax.plot(prob_pred, prob_true, marker="o", label=f"{name} (Brier={brier:.4f})")
    ax.set_xlabel("Mean Predicted Churn Probability")
    ax.set_ylabel("Observed Churn Fraction")
    ax.set_title("Validation Probability Calibration Curves (RET-025)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.savefig(FIGURES_DIR / "05_calibration_curve.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Select champion based on validation evidence:
    # Choose whichever XGBoost variant (raw vs sigmoid-calibrated) has lower Brier/ECE while preserving top ROC-AUC/PR-AUC
    raw_row = comp_df.loc[comp_df["candidate"] == "RET-022_XGBoost_Tuned"].iloc[0]
    cal_row = comp_df.loc[comp_df["candidate"] == "RET-025_XGBoost_SigmoidCalibrated"].iloc[0]
    if (cal_row["val_brier"] < raw_row["val_brier"]) and (cal_row["val_roc_auc"] >= raw_row["val_roc_auc"] - 0.002):
        champion_name = "RET-025_XGBoost_SigmoidCalibrated"
        champion_row = cal_row
    else:
        champion_name = "RET-022_XGBoost_Tuned"
        champion_row = raw_row

    champion_model = candidates[champion_name]
    chosen_threshold = float(champion_row["opt_threshold"])
    champion_sweep = sweep_map[champion_name]

    # Plot 6: Business Cost & F1 vs Threshold on val.csv
    fig, ax1 = plt.subplots(figsize=(8, 4.8))
    ax1.plot(champion_sweep["threshold"], champion_sweep["business_cost"], color="#D64550", linewidth=2, label="Total Business Cost ($)")
    ax1.axvline(chosen_threshold, color="#1D3557", linestyle="--", label=f"Optimal Threshold = {chosen_threshold:.2f}")
    ax1.axvline(0.50, color="gray", linestyle=":", label="Default Threshold = 0.50")
    ax1.set_xlabel("Classification Threshold")
    ax1.set_ylabel("Validation Business Cost ($)", color="#D64550")
    ax1.set_title(f"Threshold Optimization on Validation Set ({champion_name})")

    ax2 = ax1.twinx()
    ax2.plot(champion_sweep["threshold"], champion_sweep["recall"], color="#2E86AB", linestyle="-.", label="Recall")
    ax2.plot(champion_sweep["threshold"], champion_sweep["precision"], color="#2A9D8F", linestyle="-.", label="Precision")
    ax2.set_ylabel("Recall / Precision")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8)
    ax1.grid(alpha=0.25)
    fig.savefig(FIGURES_DIR / "06_threshold_business_cost.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Step 5: FINAL HELD-OUT TEST EVALUATION (touched ONCE!)
    dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    dummy_test_prob = dummy.predict_proba(X_test)[:, 1]
    dummy_test_metrics = evaluate_at_threshold(y_test_arr, dummy_test_prob, 0.50)

    test_prob = champion_model.predict_proba(X_test)[:, 1]
    test_metrics_opt = evaluate_at_threshold(y_test_arr, test_prob, chosen_threshold)
    test_metrics_050 = evaluate_at_threshold(y_test_arr, test_prob, 0.50)

    # Also record LogReg Default on test at its val-optimal threshold for comparison transparency
    logreg_model = candidates["RET-018_LogReg_Default"]
    logreg_opt_t = float(comp_df.loc[comp_df["candidate"] == "RET-018_LogReg_Default", "opt_threshold"].iloc[0])
    logreg_test_metrics = evaluate_at_threshold(y_test_arr, logreg_model.predict_proba(X_test)[:, 1], logreg_opt_t)

    print(f"\n=== RET-024: Held-Out Test Set Evaluation (Champion: {champion_name} @ threshold={chosen_threshold:.2f}) ===")
    print("Dummy Baseline (test): ", dummy_test_metrics)
    print("LogReg Default (test @ val-opt):", logreg_test_metrics)
    print("Champion @ 0.50 (test):", test_metrics_050)
    print("Champion @ opt  (test):", test_metrics_opt)

    # Plot 7: Confusion matrix, ROC curve, PR curve on held-out test set
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.5))
    cm = np.array([[test_metrics_opt["tn"], test_metrics_opt["fp"]], [test_metrics_opt["fn"], test_metrics_opt["tp"]]])
    axes[0].imshow(cm, cmap="Blues")
    axes[0].set_xticks([0, 1])
    axes[0].set_yticks([0, 1])
    axes[0].set_xticklabels(["Pred No", "Pred Yes"])
    axes[0].set_yticklabels(["Actual No", "Actual Yes"])
    axes[0].set_title(f"Test Confusion Matrix (t={chosen_threshold:.2f})")
    for i in range(2):
        for j in range(2):
            axes[0].text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=12)

    fpr, tpr, _ = roc_curve(y_test_arr, test_prob)
    axes[1].plot(fpr, tpr, color="#2E86AB", linewidth=2, label=f"Champion ROC-AUC = {test_metrics_opt['roc_auc']:.4f}")
    axes[1].plot([0, 1], [0, 1], "k--", label="Random (0.50)")
    axes[1].set_xlabel("False Positive Rate")
    axes[1].set_ylabel("True Positive Rate (Recall)")
    axes[1].set_title("Held-Out Test ROC Curve")
    axes[1].legend(fontsize=8.5)
    axes[1].grid(alpha=0.25)

    prec_curve, rec_curve, _ = precision_recall_curve(y_test_arr, test_prob)
    axes[2].plot(rec_curve, prec_curve, color="#D64550", linewidth=2, label=f"Champion PR-AUC = {test_metrics_opt['pr_auc']:.4f}")
    axes[2].axhline(y_test_arr.mean(), color="gray", linestyle="--", label=f"No-Skill Baseline ({y_test_arr.mean():.3f})")
    axes[2].set_xlabel("Recall")
    axes[2].set_ylabel("Precision")
    axes[2].set_title("Held-Out Test Precision-Recall Curve")
    axes[2].legend(fontsize=8.5)
    axes[2].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "07_test_evaluation_curves.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Step 6: RET-026 Error Analysis on held-out test set
    test_err = X_test.copy()
    test_err["actual"] = y_test_arr
    test_err["prob"] = test_prob
    test_err["pred"] = (test_prob >= chosen_threshold).astype(int)
    test_err["error_type"] = np.select(
        [
            (test_err["actual"] == 1) & (test_err["pred"] == 1),
            (test_err["actual"] == 0) & (test_err["pred"] == 0),
            (test_err["actual"] == 0) & (test_err["pred"] == 1),
            (test_err["actual"] == 1) & (test_err["pred"] == 0),
        ],
        ["TP", "TN", "FP", "FN"],
        default="Other",
    )
    test_err["tenure_bucket"] = pd.cut(
        test_err["tenure"], bins=[-1, 12, 24, 48, 72], labels=["0-12m", "13-24m", "25-48m", "49-72m"]
    )

    segment_error_summary: Dict[str, Any] = {}
    for col in ["Contract", "tenure_bucket", "InternetService", "SeniorCitizen", "gender"]:
        grp = test_err.groupby(col, observed=False).apply(
            lambda g: pd.Series(
                {
                    "count": int(len(g)),
                    "actual_churn_rate": round(float(g["actual"].mean()), 4),
                    "accuracy": round(float((g["actual"] == g["pred"]).mean()), 4),
                    "recall": round(float(recall_score(g["actual"], g["pred"], zero_division=0)), 4),
                    "precision": round(float(precision_score(g["actual"], g["pred"], zero_division=0)), 4),
                    "fp_count": int((g["error_type"] == "FP").sum()),
                    "fn_count": int((g["error_type"] == "FN").sum()),
                }
            ),
            include_groups=False,
        )
        segment_error_summary[col] = grp.reset_index().to_dict(orient="records")

    fp_profile = test_err[test_err["error_type"] == "FP"][["tenure", "MonthlyCharges"]].mean().round(2).to_dict()
    fn_profile = test_err[test_err["error_type"] == "FN"][["tenure", "MonthlyCharges"]].mean().round(2).to_dict()
    tp_profile = test_err[test_err["error_type"] == "TP"][["tenure", "MonthlyCharges"]].mean().round(2).to_dict()
    tn_profile = test_err[test_err["error_type"] == "TN"][["tenure", "MonthlyCharges"]].mean().round(2).to_dict()

    # Step 7: RET-028 Package versioned model bundle & metadata
    artifact_bundle = {
        "model": champion_model,
        "model_name": champion_name,
        "model_version": MODEL_VERSION,
        "threshold": chosen_threshold,
        "feature_columns": RAW_FEATURE_COLUMNS,
        "positive_label": "Yes",
        "negative_label": "No",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    model_path = ARTIFACTS_DIR / "retainai_model_v1.joblib"
    joblib.dump(artifact_bundle, model_path)

    sprint4_report = {
        "champion_name": champion_name,
        "model_version": MODEL_VERSION,
        "chosen_threshold": chosen_threshold,
        "business_costs": {"cost_fn": COST_FN, "cost_fp": COST_FP},
        "validation_comparison": comp_df.to_dict(orient="records"),
        "test_dummy_baseline": dummy_test_metrics,
        "test_logreg_comparison": logreg_test_metrics,
        "test_champion_at_050": test_metrics_050,
        "test_champion_at_opt": test_metrics_opt,
        "error_analysis": {
            "mean_profiles": {"TP": tp_profile, "TN": tn_profile, "FP": fp_profile, "FN": fn_profile},
            "segments": segment_error_summary,
        },
    }
    (REPORTS_DIR / "sprint4_evaluation.json").write_text(json.dumps(sprint4_report, indent=2), encoding="utf-8")

    metadata = {
        "model_name": champion_name,
        "model_version": MODEL_VERSION,
        "artifact_path": str(model_path),
        "operating_threshold": chosen_threshold,
        "feature_columns": RAW_FEATURE_COLUMNS,
        "test_metrics": test_metrics_opt,
    }
    (ARTIFACTS_DIR / "model_metadata_v1.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"\nPackaged approved model to {model_path} and saved reports/sprint4_evaluation.json")


if __name__ == "__main__":
    run_sprint4()
