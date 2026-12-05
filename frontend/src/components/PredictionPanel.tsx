import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Info,
  ShieldAlert,
} from "lucide-react";
import {
  OPERATING_THRESHOLD,
  type CustomerFeatures,
  type PredictionResponse,
} from "../types/retainai";

interface PredictionPanelProps {
  result: PredictionResponse | null;
  features: CustomerFeatures;
  error: string | null;
  isLoading: boolean;
  activeModelVersion?: string | null;
  activeThreshold?: number | null;
}

function getObservedRiskSignals(features: CustomerFeatures): string[] {
  const signals: string[] = [];
  if (features.Contract === "Month-to-month") {
    signals.push("Month-to-month contract (42.7% historical segment churn)");
  }
  if (features.tenure <= 12) {
    signals.push(`Early-tenure subscriber (${features.tenure}m; 0–12m churn is 47.4%)`);
  }
  if (features.PaymentMethod === "Electronic check") {
    signals.push("Electronic check payment (highest payment-channel churn)");
  }
  if (features.InternetService === "Fiber optic") {
    signals.push("Fiber optic service (41.9% segment churn)");
  }
  if (
    features.InternetService !== "No" &&
    features.TechSupport === "No" &&
    features.OnlineSecurity === "No"
  ) {
    signals.push("No Online Security or Tech Support add-ons");
  }
  if (signals.length === 0) {
    signals.push("Longer commitment / lower-churn profile attributes");
  }
  return signals;
}

export function PredictionPanel({
  result,
  features,
  error,
  isLoading,
  activeModelVersion,
  activeThreshold,
}: PredictionPanelProps) {
  const effectiveThreshold =
    result?.prediction.threshold_used ?? activeThreshold ?? OPERATING_THRESHOLD;
  const effectiveVersion =
    result?.model_version ?? activeModelVersion ?? "1.0.0";
  if (error) {
    return (
      <aside className="card result-card sticky-panel">
        <div className="alert-error">
          <AlertTriangle size={18} />
          <div>
            <strong>Prediction Failed</strong>
            <p>{error}</p>
          </div>
        </div>
      </aside>
    );
  }

  if (isLoading) {
    return (
      <aside className="card result-card sticky-panel">
        <div className="loading-state">
          <div className="spinner" />
          <p className="loading-title">Evaluating subscriber profile…</p>
          <p className="muted-text">
            Applying preprocessing pipeline &amp; calibrated XGBoost v1.0.0.
          </p>
        </div>
      </aside>
    );
  }

  if (!result) {
    return (
      <aside className="card result-card sticky-panel">
        <div className="empty-assessment">
          <div className="empty-icon">
            <Activity size={20} />
          </div>
          <h3>Retention Risk Assessment</h3>
          <p className="muted-text">
            Submit a subscriber profile on the left to generate a calibrated churn
            probability and retention recommendation.
          </p>
          <div className="model-specs">
            <div className="spec-row">
              <span>Active Model</span>
              <span className="mono">v{effectiveVersion}</span>
            </div>
            <div className="spec-row">
              <span>Decision Threshold</span>
              <span className="mono">{(effectiveThreshold * 100).toFixed(1)}%</span>
            </div>
            <div className="spec-row">
              <span>Test Calibration (ECE)</span>
              <span className="mono">3.25%</span>
            </div>
            <div className="spec-row">
              <span>Test Churn Recall</span>
              <span className="mono">91.81%</span>
            </div>
          </div>
        </div>
      </aside>
    );
  }

  const prob = result.prediction.churn_probability;
  const probPct = (prob * 100).toFixed(2);
  const thresholdPct = effectiveThreshold * 100;
  const isChurn = result.prediction.churn === "Yes";

  const tier =
    prob >= 0.5 ? "high" : isChurn || prob >= effectiveThreshold ? "watch" : "low";

  const tierMeta = {
    high: {
      label: "High Churn Risk",
      action:
        "Prioritize direct retention specialist outreach and targeted contract-upgrade incentive.",
      icon: <ShieldAlert size={18} />,
    },
    watch: {
      label: "Elevated Watch Tier",
      action: `Above the ${thresholdPct.toFixed(1)}% operating threshold. Send low-cost check-in or add-on bundle nudge.`,
      icon: <AlertTriangle size={18} />,
    },
    low: {
      label: "Low Risk (Retained)",
      action:
        "Below operating cutoff; no retention intervention spend required.",
      icon: <CheckCircle2 size={18} />,
    },
  }[tier];

  const signals = getObservedRiskSignals(features);

  return (
    <aside className="card result-card sticky-panel">
      <div className={`decision-banner banner-${tier}`}>
        <div className="banner-top">
          <span className="banner-badge">
            {tierMeta.icon}
            {tierMeta.label}
          </span>
          <span className="mono class-pill">Churn = {result.prediction.churn}</span>
        </div>
        <div className="prob-hero">
          <span className="prob-value mono">{probPct}%</span>
          <span className="prob-caption">Estimated Churn Probability</span>
        </div>
      </div>

      {/* Threshold comparison bar */}
      <div className="threshold-box">
        <div className="threshold-header">
          <span>Probability vs. Operating Cutoff</span>
          <span className="mono">Cutoff: {thresholdPct.toFixed(1)}%</span>
        </div>
        <div className="gauge-track">
          <div
            className={`gauge-fill fill-${tier}`}
            style={{ width: `${Math.min(100, Math.max(2, prob * 100))}%` }}
          />
          <div
            className="threshold-marker"
            style={{ left: `${thresholdPct}%` }}
            title={`Operating Threshold: ${thresholdPct}%`}
          />
        </div>
        <div className="gauge-scale mono">
          <span>0%</span>
          <span>50%</span>
          <span>100%</span>
        </div>
      </div>

      <div className="guidance-box">
        <h4>Recommended Action</h4>
        <p>{tierMeta.action}</p>
      </div>

      <div className="signals-box">
        <h4>Observed Profile Signals</h4>
        <ul>
          {signals.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ul>
      </div>

      <div className="caveat-note">
        <Info size={14} />
        <span>
          Probability reflects statistical likelihood (ECE 3.25%), not certainty
          {isChurn ? "—human review guides final offer sizing." : "."}
        </span>
      </div>

      <div className="audit-footer mono">
        <div>
          <span>Request ID</span>
          <strong>{result.request_id}</strong>
        </div>
        <div>
          <span>Model</span>
          <strong>v{result.model_version}</strong>
        </div>
      </div>
    </aside>
  );
}
