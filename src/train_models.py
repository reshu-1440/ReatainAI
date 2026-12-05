"""Sprint 3 model development, hyperparameter tuning, and MLflow tracking.

Covers RET-017 through RET-023:
- Uses ONLY data/processed/train.csv and data/processed/val.csv.
- Held-out data/processed/test.csv is NEVER touched in Sprint 3.
- Wraps every classifier inside a Pipeline with build_preprocessing_pipeline()
  so CV folds and validation scoring remain strictly leakage-free.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    make_scorer,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.preprocessing import (
    RANDOM_STATE,
    RAW_FEATURE_COLUMNS,
    build_preprocessing_pipeline,
)


PROCESSED_DIR = Path("data/processed")
REPORTS_DIR = Path("reports")
CANDIDATES_DIR = Path("artifacts/candidates")
MLFLOW_TRACKING_URI = "sqlite:///artifacts/mlflow.db"
EXPERIMENT_NAME = "RetainAI-Sprint3-Churn"


def load_train_val() -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Load training and validation splits only (never load test.csv here)."""
    train_df = pd.read_csv(PROCESSED_DIR / "train.csv")
    val_df = pd.read_csv(PROCESSED_DIR / "val.csv")
    return (
        train_df[RAW_FEATURE_COLUMNS],
        train_df["target"],
        val_df[RAW_FEATURE_COLUMNS],
        val_df["target"],
    )


def compute_classification_metrics(
    y_true: pd.Series,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
) -> Dict[str, float]:
    """Compute imbalanced-aware binary classification metrics."""
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
    }


def make_pipeline(classifier: Any) -> Pipeline:
    """Pair fresh preprocessing pipeline with a candidate classifier."""
    return Pipeline(
        steps=[
            ("preprocessor", build_preprocessing_pipeline()),
            ("classifier", classifier),
        ]
    )


def evaluate_and_log_run(
    run_name: str,
    ticket_id: str,
    pipeline: Pipeline,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    cv: StratifiedKFold,
    params_to_log: Dict[str, Any],
) -> Tuple[Dict[str, Any], Pipeline]:
    """Run 5-fold CV on train, fit on full train, evaluate train & val, and log to MLflow."""
    scoring = {
        "roc_auc": "roc_auc",
        "pr_auc": "average_precision",
        "f1": "f1",
        "recall": "recall",
        "precision": make_scorer(precision_score, zero_division=0),
    }
    cv_res = cross_validate(pipeline, X_train, y_train, cv=cv, scoring=scoring, n_jobs=-1)

    pipeline.fit(X_train, y_train)
    train_prob = pipeline.predict_proba(X_train)[:, 1]
    train_pred = pipeline.predict(X_train)
    val_prob = pipeline.predict_proba(X_val)[:, 1]
    val_pred = pipeline.predict(X_val)

    train_metrics = compute_classification_metrics(y_train, train_pred, train_prob)
    val_metrics = compute_classification_metrics(y_val, val_pred, val_prob)
    cv_metrics = {
        f"cv_{k}": float(np.mean(cv_res[f"test_{k}"]))
        for k in scoring
    }

    with mlflow.start_run(run_name=run_name) as run:
        mlflow.set_tag("ticket_id", ticket_id)
        mlflow.log_params({k: str(v) for k, v in params_to_log.items()})
        mlflow.log_metrics({f"train_{k}": v for k, v in train_metrics.items()})
        mlflow.log_metrics({f"val_{k}": v for k, v in val_metrics.items()})
        mlflow.log_metrics(cv_metrics)
        mlflow.sklearn.log_model(
            pipeline, name="model", serialization_format="cloudpickle"
        )
        run_id = run.info.run_id

    record = {
        "run_name": run_name,
        "ticket_id": ticket_id,
        "mlflow_run_id": run_id,
        "train_roc_auc": round(train_metrics["roc_auc"], 4),
        "val_accuracy": round(val_metrics["accuracy"], 4),
        "val_precision": round(val_metrics["precision"], 4),
        "val_recall": round(val_metrics["recall"], 4),
        "val_f1": round(val_metrics["f1"], 4),
        "val_roc_auc": round(val_metrics["roc_auc"], 4),
        "val_pr_auc": round(val_metrics["pr_auc"], 4),
        "cv_roc_auc": round(cv_metrics["cv_roc_auc"], 4),
        "cv_pr_auc": round(cv_metrics["cv_pr_auc"], 4),
        "cv_f1": round(cv_metrics["cv_f1"], 4),
        "params": params_to_log,
    }
    return record, pipeline


def run_hyperparameter_tuning(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    cv: StratifiedKFold,
) -> Tuple[List[Dict[str, Any]], Dict[str, Pipeline]]:
    """RET-022: Tune Logistic Regression, Random Forest, and XGBoost on train CV only."""
    search_specs = [
        (
            "RET-022_LogReg_Tuned",
            LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
            {
                "classifier__C": [0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0],
                "classifier__class_weight": [None, "balanced"],
            },
            14,
        ),
        (
            "RET-022_RandomForest_Tuned",
            RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1),
            {
                "classifier__n_estimators": [150, 250, 400],
                "classifier__max_depth": [5, 7, 9, 12],
                "classifier__min_samples_leaf": [5, 10, 20],
                "classifier__max_features": ["sqrt", 0.5],
                "classifier__class_weight": [None, "balanced_subsample"],
            },
            16,
        ),
        (
            "RET-022_XGBoost_Tuned",
            XGBClassifier(eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1),
            {
                "classifier__n_estimators": [100, 200, 300],
                "classifier__max_depth": [2, 3, 4, 5],
                "classifier__learning_rate": [0.02, 0.05, 0.1],
                "classifier__subsample": [0.7, 0.85, 1.0],
                "classifier__colsample_bytree": [0.6, 0.8, 1.0],
                "classifier__min_child_weight": [1, 5, 10],
                "classifier__scale_pos_weight": [1.0, 2.77],
            },
            18,
        ),
    ]

    tuned_records: List[Dict[str, Any]] = []
    tuned_models: Dict[str, Pipeline] = {}

    for run_name, estimator, param_dist, n_iter in search_specs:
        search = RandomizedSearchCV(
            estimator=make_pipeline(estimator),
            param_distributions=param_dist,
            n_iter=n_iter,
            scoring="roc_auc",
            cv=cv,
            random_state=RANDOM_STATE,
            n_jobs=-1,
            refit=True,
        )
        search.fit(X_train, y_train)
        best_pipe = search.best_estimator_

        train_prob = best_pipe.predict_proba(X_train)[:, 1]
        train_pred = best_pipe.predict(X_train)
        val_prob = best_pipe.predict_proba(X_val)[:, 1]
        val_pred = best_pipe.predict(X_val)

        train_metrics = compute_classification_metrics(y_train, train_pred, train_prob)
        val_metrics = compute_classification_metrics(y_val, val_pred, val_prob)

        # Also score PR-AUC & F1 on CV for best estimator
        cv_best = cross_validate(
            best_pipe,
            X_train,
            y_train,
            cv=cv,
            scoring={"roc_auc": "roc_auc", "pr_auc": "average_precision", "f1": "f1"},
            n_jobs=-1,
        )

        clean_params = {k.replace("classifier__", ""): v for k, v in search.best_params_.items()}
        with mlflow.start_run(run_name=run_name) as run:
            mlflow.set_tag("ticket_id", "RET-022")
            mlflow.log_params({k: str(v) for k, v in clean_params.items()})
            mlflow.log_metrics({f"train_{k}": v for k, v in train_metrics.items()})
            mlflow.log_metrics({f"val_{k}": v for k, v in val_metrics.items()})
            mlflow.log_metrics(
                {
                    "cv_roc_auc": float(np.mean(cv_best["test_roc_auc"])),
                    "cv_pr_auc": float(np.mean(cv_best["test_pr_auc"])),
                    "cv_f1": float(np.mean(cv_best["test_f1"])),
                }
            )
            mlflow.sklearn.log_model(
                best_pipe, name="model", serialization_format="cloudpickle"
            )
            run_id = run.info.run_id

        tuned_records.append(
            {
                "run_name": run_name,
                "ticket_id": "RET-022",
                "mlflow_run_id": run_id,
                "train_roc_auc": round(train_metrics["roc_auc"], 4),
                "val_accuracy": round(val_metrics["accuracy"], 4),
                "val_precision": round(val_metrics["precision"], 4),
                "val_recall": round(val_metrics["recall"], 4),
                "val_f1": round(val_metrics["f1"], 4),
                "val_roc_auc": round(val_metrics["roc_auc"], 4),
                "val_pr_auc": round(val_metrics["pr_auc"], 4),
                "cv_roc_auc": round(float(np.mean(cv_best["test_roc_auc"])), 4),
                "cv_pr_auc": round(float(np.mean(cv_best["test_pr_auc"])), 4),
                "cv_f1": round(float(np.mean(cv_best["test_f1"])), 4),
                "params": clean_params,
            }
        )
        tuned_models[run_name] = best_pipe

    return tuned_records, tuned_models


def extract_insights(
    fitted_models: Dict[str, Pipeline],
) -> Dict[str, Any]:
    """Extract Logistic Regression coefficients and Random Forest importances."""
    insights: Dict[str, Any] = {}

    if "RET-018_LogReg_Default" in fitted_models:
        pipe = fitted_models["RET-018_LogReg_Default"]
        names = pipe.named_steps["preprocessor"].named_steps["column_transformer"].get_feature_names_out()
        coefs = pipe.named_steps["classifier"].coef_[0]
        coef_df = pd.DataFrame({"feature": names, "coef": coefs}).sort_values("coef", ascending=False)
        insights["logreg_top_positive"] = coef_df.head(8).round(4).to_dict(orient="records")
        insights["logreg_top_negative"] = coef_df.tail(8).round(4).to_dict(orient="records")

    if "RET-020_RandomForest" in fitted_models:
        pipe = fitted_models["RET-020_RandomForest"]
        names = pipe.named_steps["preprocessor"].named_steps["column_transformer"].get_feature_names_out()
        imps = pipe.named_steps["classifier"].feature_importances_
        imp_df = pd.DataFrame({"feature": names, "importance": imps}).sort_values("importance", ascending=False)
        insights["rf_top_features"] = imp_df.head(10).round(4).to_dict(orient="records")

    return insights


def run_sprint3_experiments() -> None:
    """Execute all Sprint 3 baseline, candidate, and tuning experiments."""
    Path("artifacts").mkdir(parents=True, exist_ok=True)
    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT_NAME)

    X_train, y_train, X_val, y_val = load_train_val()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    experiments = [
        (
            "RET-017_Dummy_MostFrequent",
            "RET-017",
            DummyClassifier(strategy="most_frequent"),
            {"strategy": "most_frequent"},
        ),
        (
            "RET-017_Dummy_Stratified",
            "RET-017",
            DummyClassifier(strategy="stratified", random_state=RANDOM_STATE),
            {"strategy": "stratified"},
        ),
        (
            "RET-018_LogReg_Default",
            "RET-018",
            LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
            {"C": 1.0, "class_weight": None},
        ),
        (
            "RET-018_LogReg_Balanced",
            "RET-018",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE),
            {"C": 1.0, "class_weight": "balanced"},
        ),
        (
            "RET-019_DecisionTree_Unconstrained",
            "RET-019",
            DecisionTreeClassifier(random_state=RANDOM_STATE),
            {"max_depth": None, "min_samples_leaf": 1},
        ),
        (
            "RET-019_DecisionTree_Depth5",
            "RET-019",
            DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=RANDOM_STATE),
            {"max_depth": 5, "min_samples_leaf": 20},
        ),
        (
            "RET-020_RandomForest",
            "RET-020",
            RandomForestClassifier(
                n_estimators=200, max_depth=8, min_samples_leaf=10, random_state=RANDOM_STATE, n_jobs=-1
            ),
            {"n_estimators": 200, "max_depth": 8, "min_samples_leaf": 10},
        ),
        (
            "RET-021_XGBoost_Base",
            "RET-021",
            XGBClassifier(
                n_estimators=200,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                eval_metric="logloss",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            {"n_estimators": 200, "max_depth": 4, "learning_rate": 0.05},
        ),
    ]

    all_records: List[Dict[str, Any]] = []
    fitted_models: Dict[str, Pipeline] = {}

    for run_name, ticket_id, clf, params in experiments:
        record, fitted = evaluate_and_log_run(
            run_name=run_name,
            ticket_id=ticket_id,
            pipeline=make_pipeline(clf),
            X_train=X_train,
            y_train=y_train,
            X_val=X_val,
            y_val=y_val,
            cv=cv,
            params_to_log=params,
        )
        all_records.append(record)
        fitted_models[run_name] = fitted

    tuned_records, tuned_models = run_hyperparameter_tuning(X_train, y_train, X_val, y_val, cv)
    all_records.extend(tuned_records)
    fitted_models.update(tuned_models)

    # Save top candidate pipelines for Sprint 4 evaluation & calibration (still no test.csv touched!)
    for name in [
        "RET-018_LogReg_Default",
        "RET-022_LogReg_Tuned",
        "RET-022_RandomForest_Tuned",
        "RET-022_XGBoost_Tuned",
    ]:
        joblib.dump(fitted_models[name], CANDIDATES_DIR / f"{name}.joblib")

    results_df = pd.DataFrame(all_records)
    results_df.to_csv(REPORTS_DIR / "sprint3_experiments.csv", index=False)

    insights = extract_insights(fitted_models)
    payload = {
        "mlflow_tracking_uri": MLFLOW_TRACKING_URI,
        "experiment_name": EXPERIMENT_NAME,
        "runs": all_records,
        "insights": insights,
    }
    (REPORTS_DIR / "sprint3_experiments.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    cols = ["run_name", "train_roc_auc", "cv_roc_auc", "val_roc_auc", "val_pr_auc", "val_recall", "val_precision", "val_f1", "val_accuracy"]
    print("\n=== Sprint 3 Experiment Comparison (Train CV & Validation Only) ===")
    print(results_df[cols].to_string(index=False))
    print("\nSaved candidate pipelines to artifacts/candidates/ and experiment summary to reports/sprint3_experiments.json")


if __name__ == "__main__":
    run_sprint3_experiments()
