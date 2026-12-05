"""Model serving service supporting hot-swapping versions and thresholds."""

from __future__ import annotations

from pathlib import Path
import threading
from typing import Any, Dict
import joblib
import pandas as pd


class ModelLoadError(RuntimeError):
    """Raised when the packaged model artifact cannot be loaded or validated."""


class ModelServingService:
    """Thread-safe wrapper around the active RetainAI preprocessing+model pipeline."""

    def __init__(self, artifact_path: Path) -> None:
        self.artifact_path = Path(artifact_path)
        self._bundle: Dict[str, Any] | None = None
        self._threshold_override: float | None = None
        self._lock = threading.RLock()

    def _load_bundle_from(self, path: Path) -> Dict[str, Any]:
        if not path.exists():
            raise ModelLoadError(f"Model artifact not found at {path}")
        try:
            bundle = joblib.load(path)
        except Exception as exc:
            raise ModelLoadError(f"Failed to deserialize model artifact: {exc}") from exc

        required = {"model", "model_version", "threshold", "feature_columns"}
        missing = required - set(bundle.keys())
        if missing:
            raise ModelLoadError(f"Model bundle missing required keys: {sorted(missing)}")
        return bundle

    def load(self) -> None:
        """Load the initial configured joblib artifact bundle."""
        with self._lock:
            self._bundle = self._load_bundle_from(self.artifact_path)
            self._threshold_override = None

    def switch_model(
        self, new_artifact_path: Path, threshold_override: float | None = None
    ) -> None:
        """Atomically hot-swap the active model bundle and optional operating threshold."""
        loaded = self._load_bundle_from(Path(new_artifact_path))
        with self._lock:
            self.artifact_path = Path(new_artifact_path)
            self._bundle = loaded
            self._threshold_override = (
                float(threshold_override) if threshold_override is not None else None
            )

    def set_threshold(self, threshold: float) -> None:
        """Update the active operating threshold in memory without reloading disk artifact."""
        with self._lock:
            if not self._bundle:
                raise ModelLoadError("Model is not loaded.")
            self._threshold_override = float(threshold)

    @property
    def is_loaded(self) -> bool:
        return self._bundle is not None

    @property
    def model_version(self) -> str:
        with self._lock:
            if not self._bundle:
                raise ModelLoadError("Model is not loaded.")
            return str(self._bundle["model_version"])

    @property
    def model_name(self) -> str:
        with self._lock:
            if not self._bundle:
                raise ModelLoadError("Model is not loaded.")
            return str(self._bundle.get("model_name", "RetainAI-XGBoost-Tuned"))

    @property
    def threshold(self) -> float:
        with self._lock:
            if not self._bundle:
                raise ModelLoadError("Model is not loaded.")
            if self._threshold_override is not None:
                return self._threshold_override
            return float(self._bundle["threshold"])

    def predict_one(self, customer_features: Dict[str, Any]) -> Dict[str, Any]:
        """Run end-to-end preprocessing + model inference on one validated feature dict."""
        with self._lock:
            if not self._bundle:
                raise ModelLoadError("Model service is not initialized.")
            bundle = self._bundle
            threshold = self.threshold
            version = str(bundle["model_version"])

        columns = bundle["feature_columns"]
        df = pd.DataFrame([customer_features])[columns]
        prob = float(bundle["model"].predict_proba(df)[0, 1])
        pos_label = str(bundle.get("positive_label", "Yes"))
        neg_label = str(bundle.get("negative_label", "No"))
        label = pos_label if prob >= threshold else neg_label

        return {
            "churn": label,
            "churn_probability": round(prob, 4),
            "threshold_used": round(threshold, 4),
            "model_version": version,
        }
