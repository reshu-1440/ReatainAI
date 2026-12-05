"""Reference baseline generation and PSI / distribution drift checks (RET-049)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd

from src.preprocessing import RAW_FEATURE_COLUMNS


REFERENCE_PROFILE_PATH = Path("artifacts/reference_profile_v1.json")


def build_reference_profile(
    train_csv: Path = Path("data/processed/train.csv"),
    model_path: Path = Path("artifacts/retainai_model_v1.joblib"),
    out_path: Path = REFERENCE_PROFILE_PATH,
) -> Dict[str, Any]:
    """Compute reference feature and prediction distributions from training data."""
    df = pd.read_csv(train_csv)
    bundle = joblib.load(model_path)
    X_train = df[RAW_FEATURE_COLUMNS]
    probs = bundle["model"].predict_proba(X_train)[:, 1]
    threshold = float(bundle["threshold"])

    # Clean numeric TotalCharges cleanly (tenure==0 -> 0.0)
    tc = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    num_series = {
        "tenure": df["tenure"].astype(float),
        "MonthlyCharges": df["MonthlyCharges"].astype(float),
        "TotalCharges": tc.astype(float),
    }

    numeric_ref: Dict[str, Any] = {}
    for col, s in num_series.items():
        edges = np.quantile(s, np.linspace(0.0, 1.0, 11)).tolist()
        # Ensure strictly increasing bin edges
        for idx in range(1, len(edges)):
            if edges[idx] <= edges[idx - 1]:
                edges[idx] = edges[idx - 1] + 1e-6
        counts, _ = np.histogram(s, bins=edges)
        shares = (counts / max(1, len(s))).tolist()
        numeric_ref[col] = {
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std(ddof=0)), 4),
            "bin_edges": [round(float(x), 4) for x in edges],
            "bin_shares": [round(float(x), 6) for x in shares],
        }

    categorical_ref: Dict[str, Dict[str, float]] = {}
    for col in ["Contract", "InternetService", "PaymentMethod"]:
        dist = df[col].value_counts(normalize=True).round(4).to_dict()
        categorical_ref[col] = {str(k): float(v) for k, v in dist.items()}

    profile = {
        "model_version": str(bundle["model_version"]),
        "threshold": threshold,
        "sample_size": int(len(df)),
        "numeric": numeric_ref,
        "categorical": categorical_ref,
        "prediction_baseline": {
            "mean_probability": round(float(np.mean(probs)), 4),
            "positive_rate": round(float(np.mean(probs >= threshold)), 4),
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return profile


def compute_psi(expected_shares: List[float], actual_values: np.ndarray, bin_edges: List[float]) -> float:
    """Compute Population Stability Index (PSI) between reference bins and live values."""
    if len(actual_values) == 0:
        return 0.0
    # Extend outer edges to -inf/+inf so out-of-range live values still land in boundary bins
    edges = [-np.inf, *bin_edges[1:-1], np.inf]
    actual_counts, _ = np.histogram(actual_values, bins=edges)
    actual_shares = actual_counts / len(actual_values)

    eps = 1e-4
    psi = 0.0
    for exp_p, act_p in zip(expected_shares, actual_shares):
        e = max(float(exp_p), eps)
        a = max(float(act_p), eps)
        psi += (a - e) * np.log(a / e)
    return float(psi)


def evaluate_drift(
    live_summaries: List[Dict[str, Any]],
    live_probabilities: List[float],
    live_labels: List[str],
    reference_path: Path = REFERENCE_PROFILE_PATH,
) -> Dict[str, Any]:
    """Compare live production records against training reference profile."""
    if not reference_path.exists():
        raise FileNotFoundError(f"Reference profile missing at {reference_path}")
    ref = json.loads(reference_path.read_text(encoding="utf-8"))

    n_live = len(live_summaries)
    if n_live == 0:
        return {
            "status": "insufficient_data",
            "live_sample_size": 0,
            "min_recommended_samples": 30,
            "numeric_drift": {},
            "categorical_drift": {},
            "prediction_drift": {},
            "retrain_recommended": False,
        }

    live_df = pd.DataFrame(live_summaries)
    numeric_drift: Dict[str, Any] = {}
    any_alert = False

    for col, spec in ref["numeric"].items():
        if col not in live_df.columns:
            continue
        vals = pd.to_numeric(live_df[col], errors="coerce").dropna().to_numpy(dtype=float)
        if len(vals) == 0:
            continue
        psi = compute_psi(spec["bin_shares"], vals, spec["bin_edges"])
        z_shift = abs(float(np.mean(vals)) - spec["mean"]) / max(spec["std"], 1e-6)
        severity = "alert" if psi >= 0.25 else ("warning" if psi >= 0.10 else "ok")
        if severity == "alert":
            any_alert = True
        numeric_drift[col] = {
            "ref_mean": spec["mean"],
            "live_mean": round(float(np.mean(vals)), 4),
            "mean_shift_z": round(float(z_shift), 4),
            "psi": round(psi, 4),
            "status": severity,
        }

    categorical_drift: Dict[str, Any] = {}
    for col, ref_dist in ref["categorical"].items():
        if col not in live_df.columns:
            continue
        live_dist = live_df[col].astype(str).value_counts(normalize=True).to_dict()
        all_cats = set(ref_dist.keys()) | set(live_dist.keys())
        max_delta = max(abs(float(live_dist.get(c, 0.0)) - float(ref_dist.get(c, 0.0))) for c in all_cats)
        cat_status = "alert" if max_delta >= 0.20 else ("warning" if max_delta >= 0.10 else "ok")
        if cat_status == "alert":
            any_alert = True
        categorical_drift[col] = {
            "max_proportion_shift": round(float(max_delta), 4),
            "status": cat_status,
        }

    live_mean_prob = float(np.mean(live_probabilities))
    live_pos_rate = float(np.mean([1.0 if x == "Yes" else 0.0 for x in live_labels]))
    prob_shift = abs(live_mean_prob - ref["prediction_baseline"]["mean_probability"])
    pos_rate_shift = abs(live_pos_rate - ref["prediction_baseline"]["positive_rate"])
    pred_status = "alert" if pos_rate_shift >= 0.15 else ("warning" if pos_rate_shift >= 0.08 else "ok")
    if pred_status == "alert":
        any_alert = True

    overall = (
        "insufficient_data"
        if n_live < 30
        else ("drift_alert" if any_alert else "healthy")
    )

    return {
        "status": overall,
        "live_sample_size": n_live,
        "min_recommended_samples": 30,
        "numeric_drift": numeric_drift,
        "categorical_drift": categorical_drift,
        "prediction_drift": {
            "ref_mean_probability": ref["prediction_baseline"]["mean_probability"],
            "live_mean_probability": round(live_mean_prob, 4),
            "prob_shift": round(prob_shift, 4),
            "ref_positive_rate": ref["prediction_baseline"]["positive_rate"],
            "live_positive_rate": round(live_pos_rate, 4),
            "positive_rate_shift": round(pos_rate_shift, 4),
            "status": pred_status,
        },
        "retrain_recommended": bool(n_live >= 30 and any_alert),
    }


if __name__ == "__main__":
    p = build_reference_profile()
    print("Generated reference profile:", p["numeric"].keys(), "| baseline positive rate:", p["prediction_baseline"]["positive_rate"])
