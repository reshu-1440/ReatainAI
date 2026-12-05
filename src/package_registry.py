"""Package all approved & benchmarked RetainAI candidate models into artifacts/models/registry.json."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import joblib

from src.preprocessing import RAW_FEATURE_COLUMNS


MODELS_DIR = Path("artifacts/models")
REGISTRY_PATH = MODELS_DIR / "registry.json"


def build_model_registry() -> list[dict]:
    """Package XGBoost, Logistic Regression, and Random Forest bundles with verified Sprint 4 metrics."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    eval_data = json.loads(Path("reports/sprint4_evaluation.json").read_text(encoding="utf-8"))
    val_map = {row["candidate"]: row for row in eval_data["validation_comparison"]}

    specs = [
        {
            "version": "1.0.0",
            "model_name": "RET-022_XGBoost_Tuned",
            "algorithm": "XGBoost Classifier (Tuned)",
            "source_path": Path("artifacts/retainai_model_v1.joblib"),
            "target_path": Path("artifacts/retainai_model_v1.joblib"),
            "is_default": True,
            "is_wrapped_bundle": True,
            "val_key": "RET-022_XGBoost_Tuned",
        },
        {
            "version": "1.0.0-logreg",
            "model_name": "RET-018_LogReg_Default",
            "algorithm": "Logistic Regression (L2)",
            "source_path": Path("artifacts/candidates/RET-018_LogReg_Default.joblib"),
            "target_path": MODELS_DIR / "retainai_logreg_v1.joblib",
            "is_default": False,
            "is_wrapped_bundle": False,
            "val_key": "RET-018_LogReg_Default",
        },
        {
            "version": "1.0.0-rf",
            "model_name": "RET-022_RandomForest_Tuned",
            "algorithm": "Random Forest (Balanced)",
            "source_path": Path("artifacts/candidates/RET-022_RandomForest_Tuned.joblib"),
            "target_path": MODELS_DIR / "retainai_rf_v1.joblib",
            "is_default": False,
            "is_wrapped_bundle": False,
            "val_key": "RET-022_RandomForest_Tuned",
        },
    ]

    entries: list[dict] = []
    for spec in specs:
        val_row = val_map[spec["val_key"]]
        if not spec["is_wrapped_bundle"]:
            pipeline = joblib.load(spec["source_path"])
            bundle = {
                "model": pipeline,
                "model_name": spec["model_name"],
                "model_version": spec["version"],
                "threshold": float(val_row["opt_threshold"]),
                "feature_columns": RAW_FEATURE_COLUMNS,
                "positive_label": "Yes",
                "negative_label": "No",
                "trained_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            joblib.dump(bundle, spec["target_path"])

        entries.append(
            {
                "version": spec["version"],
                "model_name": spec["model_name"],
                "algorithm": spec["algorithm"],
                "artifact_path": spec["target_path"].as_posix(),
                "default_threshold": float(val_row["opt_threshold"]),
                "val_roc_auc": float(val_row["val_roc_auc"]),
                "val_pr_auc": float(val_row["val_pr_auc"]),
                "val_ece": float(val_row["val_ece"]),
                "val_recall": float(val_row["opt_recall"]),
                "is_default": spec["is_default"],
            }
        )

    REGISTRY_PATH.write_text(json.dumps({"models": entries}, indent=2), encoding="utf-8")
    return entries


if __name__ == "__main__":
    items = build_model_registry()
    print("Packaged registry models:", [f"{m['version']} ({m['algorithm']})" for m in items])
