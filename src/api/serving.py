"""Model serving service loading the approved RetainAI v1 joblib bundle (RET-030)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import joblib
import pandas as pd


class ModelLoadError(RuntimeError):
    """Raised when the packaged model artifact cannot be loaded or validated."""


class ModelServingService:
    """Thread-safe wrapper around the serialized RetainAI preprocessing+model pipeline."""

    def __init__(self, artifact_path: Path) -> None:
        self.artifact_path = Path(artifact_path)
        self._bundle: Dict[str, Any] | None = None

    def load(self) -> None:
        """Load joblib artifact bundle and verify required keys."""
        if not self.artifact_path.exists():
            raise ModelLoadError(f"Model artifact not found at {self.artifact_path}")
        try:
            bundle = joblib.load(self.artifact_path)
        except Exception as exc:
            raise ModelLoadError(f"Failed to deserialize model artifact: {exc}") from exc

        required = {"model", "model_version", "threshold", "feature_columns"}
        missing = required - set(bundle.keys())
        if missing:
            raise ModelLoadError(f"Model bundle missing required keys: {sorted(missing)}")
        self._bundle = bundle

    @property
    def is_loaded(self) -> bool:
        return self._bundle is not None

    @property
    def model_version(self) -> str:
        if not self._bundle:
            raise ModelLoadError("Model is not loaded.")
        return str(self._bundle["model_version"])

    @property
    def model_name(self) -> str:
        if not self._bundle:
            raise ModelLoadError("Model is not loaded.")
        return str(self._bundle.get("model_name", "RetainAI-XGBoost-Tuned"))

    @property
    def threshold(self) -> float:
        if not self._bundle:
            raise ModelLoadError("Model is not loaded.")
        return float(self._bundle["threshold"])

    def predict_one(self, customer_features: Dict[str, Any]) -> Dict[str, Any]:
        """Run end-to-end preprocessing + model inference on one validated feature dict."""
        if not self._bundle:
            raise ModelLoadError("Model service is not initialized.")

        columns = self._bundle["feature_columns"]
        df = pd.DataFrame([customer_features])[columns]
        prob = float(self._bundle["model"].predict_proba(df)[0, 1])
        threshold = self.threshold
        pos_label = str(self._bundle.get("positive_label", "Yes"))
        neg_label = str(self._bundle.get("negative_label", "No"))
        label = pos_label if prob >= threshold else neg_label

        return {
            "churn": label,
            "churn_probability": round(prob, 4),
            "threshold_used": threshold,
            "model_version": self.model_version,
        }
