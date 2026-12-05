import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Copy,
  Cpu,
  KeyRound,
  Lock,
  LogOut,
  Plus,
  RefreshCw,
  Sliders,
  Trash2,
} from "lucide-react";
import {
  activateAdminModel,
  createAdminKey,
  fetchAdminDrift,
  fetchAdminKeys,
  fetchAdminModels,
  fetchAdminPerformance,
  fetchAdminPredictions,
  fetchAdminUsage,
  recordPredictionOutcome,
  revokeAdminKey,
} from "../services/api";
import type {
  AdminPredictionItem,
  APIKeyMetadataItem,
  ClientUsageSummary,
  CreateAPIKeyResponse,
  DriftReportResponse,
  LivePerformanceResponse,
  RegistryModelItem,
} from "../types/retainai";

interface AdminDashboardProps {
  onModelUpdated: () => void;
}

export function AdminDashboard({ onModelUpdated }: AdminDashboardProps) {
  const [adminToken, setAdminToken] = useState<string>(() =>
    sessionStorage.getItem("retainai_admin_session") ?? ""
  );
  const [tokenInput, setTokenInput] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const [models, setModels] = useState<RegistryModelItem[]>([]);
  const [thresholdDraft, setThresholdDraft] = useState<number>(0.11);
  const [selectedVersion, setSelectedVersion] = useState<string>("1.0.0");
  const [modelNotice, setModelNotice] = useState<string | null>(null);

  const [performance, setPerformance] = useState<LivePerformanceResponse | null>(null);
  const [drift, setDrift] = useState<DriftReportResponse | null>(null);
  const [usage, setUsage] = useState<ClientUsageSummary[]>([]);
  const [keys, setKeys] = useState<APIKeyMetadataItem[]>([]);
  const [predictions, setPredictions] = useState<AdminPredictionItem[]>([]);

  const [newClientName, setNewClientName] = useState("");
  const [newClientEmail, setNewClientEmail] = useState("");
  const [newKeyLabel, setNewKeyLabel] = useState("production");
  const [issuedKeyBanner, setIssuedKeyBanner] = useState<CreateAPIKeyResponse | null>(null);
  const [copiedKey, setCopiedKey] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const loadAll = useCallback(
    async (token: string) => {
      setIsLoading(true);
      setActionError(null);
      try {
        const [mList, perf, driftRep, usageRep, keyList, predList] =
          await Promise.all([
            fetchAdminModels(token),
            fetchAdminPerformance(token),
            fetchAdminDrift(token),
            fetchAdminUsage(token),
            fetchAdminKeys(token),
            fetchAdminPredictions(token, 30),
          ]);
        setModels(mList);
        const active = mList.find((m) => m.is_active) ?? mList[0];
        if (active) {
          setSelectedVersion(active.version);
          setThresholdDraft(active.threshold);
        }
        setPerformance(perf);
        setDrift(driftRep);
        setUsage(usageRep.clients);
        setKeys(keyList);
        setPredictions(predList);
        return true;
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Failed to load admin console.";
        if (msg.toLowerCase().includes("admin") || msg.includes("401")) {
          setAuthError("Invalid admin credentials.");
          sessionStorage.removeItem("retainai_admin_session");
          setAdminToken("");
        } else {
          setActionError(msg);
        }
        return false;
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (adminToken) {
      void loadAll(adminToken);
    }
  }, [adminToken, loadAll]);

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    const trimmed = tokenInput.trim();
    if (!trimmed) {
      setAuthError("Enter your administrator access key.");
      return;
    }
    setAuthError(null);
    const ok = await loadAll(trimmed);
    if (ok) {
      sessionStorage.setItem("retainai_admin_session", trimmed);
      setAdminToken(trimmed);
      setTokenInput("");
    }
  }

  function handleLogout() {
    sessionStorage.removeItem("retainai_admin_session");
    setAdminToken("");
    setIssuedKeyBanner(null);
  }

  async function handleActivateModel(version: string, threshold?: number) {
    setActionError(null);
    setModelNotice(null);
    try {
      const updated = await activateAdminModel(adminToken, version, threshold);
      setModelNotice(
        `Active model switched to ${updated.model_name} (v${updated.version}) at ${(
          updated.threshold * 100
        ).toFixed(1)}% cutoff.`
      );
      await loadAll(adminToken);
      onModelUpdated();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Model update failed.");
    }
  }

  async function handleCreateKey(e: FormEvent) {
    e.preventDefault();
    setActionError(null);
    if (newClientName.trim().length < 2 || newKeyLabel.trim().length < 2) {
      setActionError("Client name and key label must be at least 2 characters.");
      return;
    }
    try {
      const created = await createAdminKey(adminToken, {
        client_name: newClientName.trim(),
        contact_email: newClientEmail.trim() || undefined,
        key_label: newKeyLabel.trim(),
      });
      setIssuedKeyBanner(created);
      setNewClientName("");
      setNewClientEmail("");
      await loadAll(adminToken);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to create API key.");
    }
  }

  async function handleRevokeKey(keyId: number) {
    setActionError(null);
    try {
      await revokeAdminKey(adminToken, keyId);
      await loadAll(adminToken);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to revoke API key.");
    }
  }

  async function handleRecordOutcome(requestId: string, actual: "Yes" | "No") {
    setActionError(null);
    try {
      await recordPredictionOutcome(adminToken, requestId, actual);
      await loadAll(adminToken);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to record outcome.");
    }
  }

  if (!adminToken) {
    return (
      <div className="admin-gate-wrap">
        <form className="card admin-gate-card" onSubmit={handleLogin}>
          <div className="empty-icon">
            <Lock size={20} />
          </div>
          <h2>Administrator Control Console</h2>
          <p className="muted-text">
            Enter your server administrator access key to manage live ML models,
            operating thresholds, drift alerts, outcome labels, and client API
            keys. Credentials are verified server-side and never bundled into UI
            code.
          </p>
          <label className="field" style={{ marginTop: "14px" }}>
            <span>Administrator Access Key</span>
            <input
              type="password"
              placeholder="Enter administrator access key..."
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
            />
          </label>
          {authError && (
            <div className="alert-error" style={{ marginTop: "12px" }}>
              <AlertTriangle size={16} />
              <span>{authError}</span>
            </div>
          )}
          <div className="admin-gate-actions">
            <button type="submit" className="btn-primary" disabled={isLoading}>
              {isLoading ? "Verifying..." : "Unlock Admin Console"}
            </button>
          </div>
        </form>
      </div>
    );
  }

  const activeModel = models.find((m) => m.is_active);
  const totalReq = usage.reduce((acc, c) => acc + c.total_requests, 0);
  const totalErr = usage.reduce((acc, c) => acc + c.error_requests, 0);
  const meanLatency =
    usage.length > 0
      ? usage.reduce((acc, c) => acc + c.avg_latency_ms, 0) / usage.length
      : 0;

  return (
    <div className="admin-stack">
      {/* Header Toolbar */}
      <div className="admin-toolbar">
        <div>
          <h2 className="card-title">MLOps Governance &amp; Model Control</h2>
          <p className="card-subtitle">
            Hot-swap models, tune operating thresholds, monitor PSI drift, and track
            realized accuracy from ground-truth outcomes.
          </p>
        </div>
        <div className="preset-actions">
          <button
            type="button"
            className="btn-ghost"
            onClick={() => void loadAll(adminToken)}
            disabled={isLoading}
          >
            <RefreshCw size={14} className={isLoading ? "spin" : ""} />
            Refresh Telemetry
          </button>
          <button type="button" className="btn-ghost" onClick={handleLogout}>
            <LogOut size={14} />
            Lock Console
          </button>
        </div>
      </div>

      {actionError && <div className="alert-error">{actionError}</div>}
      {modelNotice && (
        <div className="alert-success">
          <CheckCircle2 size={16} />
          <span>{modelNotice}</span>
        </div>
      )}

      {/* Top KPI Strip */}
      <div className="kpi-grid">
        <div className="card kpi-card">
          <span className="kpi-label">Active Production Model</span>
          <span className="kpi-value mono" style={{ fontSize: "18px" }}>
            {activeModel ? `v${activeModel.version}` : "—"}
          </span>
          <span className="kpi-sub">
            Cutoff: {activeModel ? `${(activeModel.threshold * 100).toFixed(1)}%` : "—"}
          </span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">Realized Live Accuracy</span>
          <span className="kpi-value mono">
            {performance?.accuracy !== null && performance?.accuracy !== undefined
              ? `${(performance.accuracy * 100).toFixed(1)}%`
              : "Awaiting Labels"}
          </span>
          <span className="kpi-sub">
            {performance ? `${performance.labeled_count} labeled / ${performance.unlabeled_count} pending` : ""}
          </span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">Realized Churn Recall</span>
          <span className="kpi-value mono">
            {performance?.recall !== null && performance?.recall !== undefined
              ? `${(performance.recall * 100).toFixed(1)}%`
              : "—"}
          </span>
          <span className="kpi-sub">
            Brier: {performance?.brier_score !== null && performance?.brier_score !== undefined ? performance.brier_score.toFixed(4) : "—"}
          </span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">API Latency &amp; Errors</span>
          <span className="kpi-value mono">{meanLatency.toFixed(1)} ms</span>
          <span className="kpi-sub">
            {totalReq} total req · {totalErr} errors
          </span>
        </div>
      </div>

      {/* Row 1: Model Registry & Live Threshold Control + Realized Performance */}
      <div className="admin-two-col">
        <section className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Cpu size={15} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
                Model Registry &amp; Live Controls
              </h3>
              <p className="card-subtitle">
                Switch active algorithm or adjust operating cutoff without restarting API.
              </p>
            </div>
          </div>

          <div className="admin-section-body">
            <div className="threshold-control-box">
              <div className="threshold-header">
                <span>
                  <Sliders size={13} style={{ verticalAlign: "text-bottom", marginRight: 5 }} />
                  Operating Threshold ({selectedVersion})
                </span>
                <strong className="mono">{(thresholdDraft * 100).toFixed(1)}%</strong>
              </div>
              <input
                type="range"
                min={0.05}
                max={0.9}
                step={0.01}
                value={thresholdDraft}
                onChange={(e) => setThresholdDraft(Number(e.target.value))}
                className="threshold-slider"
              />
              <div className="threshold-actions">
                <span className="muted-text" style={{ fontSize: 12 }}>
                  Lower = higher Recall; Higher = higher Precision &amp; Accuracy.
                </span>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => void handleActivateModel(selectedVersion, thresholdDraft)}
                >
                  Apply Threshold
                </button>
              </div>
            </div>

            <div className="table-wrap">
              <table className="history-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Val ROC-AUC</th>
                    <th>Val ECE</th>
                    <th>Cutoff</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {models.map((m) => (
                    <tr key={m.version}>
                      <td>
                        <strong>{m.algorithm}</strong>
                        <div className="mono muted-text" style={{ fontSize: 11 }}>
                          v{m.version}
                        </div>
                      </td>
                      <td className="mono">{m.val_roc_auc?.toFixed(4) ?? "—"}</td>
                      <td className="mono">{m.val_ece?.toFixed(4) ?? "—"}</td>
                      <td className="mono">{(m.threshold * 100).toFixed(1)}%</td>
                      <td>
                        {m.is_active ? (
                          <span className="status-pill pill-no">Active</span>
                        ) : (
                          <button
                            type="button"
                            className="btn-ghost"
                            onClick={() => void handleActivateModel(m.version)}
                          >
                            Activate
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        {/* Live Confusion Matrix & Drift Summary */}
        <section className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Activity size={15} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
                Live Performance &amp; Drift Monitor
              </h3>
              <p className="card-subtitle">
                PSI data drift (immediate) &amp; ground-truth confusion matrix (delayed).
              </p>
            </div>
            {drift && (
              <span
                className={`status-pill ${
                  drift.status === "drift_alert"
                    ? "pill-yes"
                    : drift.status === "healthy"
                    ? "pill-no"
                    : "pill-warn"
                }`}
              >
                {drift.status === "drift_alert"
                  ? "Drift Alert · Retrain"
                  : drift.status === "healthy"
                  ? "Distribution Healthy"
                  : `Samples: ${drift.live_sample_size}/${drift.min_recommended_samples}`}
              </span>
            )}
          </div>

          <div className="admin-section-body">
            {performance && (
              <div className="cm-grid">
                <div className="cm-cell cm-good">
                  <span>True Negative (TN)</span>
                  <strong className="mono">{performance.confusion_matrix.tn}</strong>
                </div>
                <div className="cm-cell cm-warn">
                  <span>False Positive (FP)</span>
                  <strong className="mono">{performance.confusion_matrix.fp}</strong>
                </div>
                <div className="cm-cell cm-bad">
                  <span>False Negative (FN)</span>
                  <strong className="mono">{performance.confusion_matrix.fn}</strong>
                </div>
                <div className="cm-cell cm-good">
                  <span>True Positive (TP)</span>
                  <strong className="mono">{performance.confusion_matrix.tp}</strong>
                </div>
              </div>
            )}

            {drift && drift.live_sample_size > 0 && (
              <div className="table-wrap" style={{ marginTop: 14 }}>
                <table className="history-table">
                  <thead>
                    <tr>
                      <th>Feature</th>
                      <th>Train Mean</th>
                      <th>Live Mean</th>
                      <th>PSI</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(drift.numeric_drift).map(([feat, d]) => (
                      <tr key={feat}>
                        <td className="mono">{feat}</td>
                        <td className="mono">{d.ref_mean}</td>
                        <td className="mono">{d.live_mean}</td>
                        <td className="mono">{d.psi.toFixed(4)}</td>
                        <td>
                          <span
                            className={`status-pill ${
                              d.status === "alert"
                                ? "pill-yes"
                                : d.status === "warning"
                                ? "pill-warn"
                                : "pill-no"
                            }`}
                          >
                            {d.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      </div>

      {/* Row 2: Ground-Truth Outcome Feedback */}
      <section className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Ground-Truth Outcome Feedback Loop</h3>
            <p className="card-subtitle">
              Record whether scored subscribers actually churned to measure true live accuracy &amp; calibration.
            </p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="history-table">
            <thead>
              <tr>
                <th>Request ID</th>
                <th>Client</th>
                <th>Model</th>
                <th>Predicted</th>
                <th>Prob</th>
                <th>Actual Outcome</th>
                <th>Record Ground Truth</th>
              </tr>
            </thead>
            <tbody>
              {predictions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-table">
                    No predictions recorded yet. Run a prediction from Risk Predictor first.
                  </td>
                </tr>
              ) : (
                predictions.map((p) => (
                  <tr key={p.request_id}>
                    <td className="mono">{p.request_id.slice(0, 8)}…</td>
                    <td>{p.client_name}</td>
                    <td className="mono">v{p.model_version}</td>
                    <td>
                      <span
                        className={`status-pill ${
                          p.predicted_churn === "Yes" ? "pill-yes" : "pill-no"
                        }`}
                      >
                        {p.predicted_churn}
                      </span>
                    </td>
                    <td className="mono">{(p.churn_probability * 100).toFixed(1)}%</td>
                    <td>
                      {p.actual_churn ? (
                        <span
                          className={`status-pill ${
                            p.actual_churn === "Yes" ? "pill-yes" : "pill-no"
                          }`}
                        >
                          {p.actual_churn}
                        </span>
                      ) : (
                        <span className="muted-text">Pending</span>
                      )}
                    </td>
                    <td>
                      <div className="preset-actions">
                        <button
                          type="button"
                          className="btn-ghost"
                          onClick={() => void handleRecordOutcome(p.request_id, "Yes")}
                        >
                          Actual: Yes
                        </button>
                        <button
                          type="button"
                          className="btn-ghost"
                          onClick={() => void handleRecordOutcome(p.request_id, "No")}
                        >
                          Actual: No
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Row 3: API Keys & Usage Governance */}
      <div className="admin-two-col">
        <section className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <KeyRound size={15} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
                API Key Governance
              </h3>
              <p className="card-subtitle">
                Issue new client keys (shown once) or revoke compromised credentials.
              </p>
            </div>
          </div>

          <div className="admin-section-body">
            <form className="key-form-grid" onSubmit={handleCreateKey}>
              <input
                type="text"
                placeholder="Client Name (e.g. BillingApp)"
                value={newClientName}
                onChange={(e) => setNewClientName(e.target.value)}
              />
              <input
                type="email"
                placeholder="Contact Email (optional)"
                value={newClientEmail}
                onChange={(e) => setNewClientEmail(e.target.value)}
              />
              <input
                type="text"
                placeholder="Key Label"
                value={newKeyLabel}
                onChange={(e) => setNewKeyLabel(e.target.value)}
              />
              <button type="submit" className="btn-primary">
                <Plus size={14} /> Issue Key
              </button>
            </form>

            {issuedKeyBanner && (
              <div className="alert-success" style={{ marginTop: 12, flexDirection: "column", alignItems: "flex-start" }}>
                <strong>New API Key Issued for {issuedKeyBanner.client_name} (copy now — shown once):</strong>
                <div className="key-code-row">
                  <code className="mono">{issuedKeyBanner.raw_api_key}</code>
                  <button
                    type="button"
                    className="btn-ghost"
                    onClick={() => {
                      void navigator.clipboard.writeText(issuedKeyBanner.raw_api_key);
                      setCopiedKey(true);
                      setTimeout(() => setCopiedKey(false), 1800);
                    }}
                  >
                    <Copy size={13} />
                    {copiedKey ? "Copied" : "Copy"}
                  </button>
                </div>
              </div>
            )}

            <div className="table-wrap" style={{ marginTop: 14 }}>
              <table className="history-table">
                <thead>
                  <tr>
                    <th>Prefix</th>
                    <th>Client</th>
                    <th>Label</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {keys.map((k) => (
                    <tr key={k.key_id}>
                      <td className="mono">{k.key_prefix}…</td>
                      <td>{k.client_name}</td>
                      <td>{k.label}</td>
                      <td>
                        <span className={`status-pill ${k.is_active ? "pill-no" : "pill-yes"}`}>
                          {k.is_active ? "Active" : "Revoked"}
                        </span>
                      </td>
                      <td>
                        {k.is_active && (
                          <button
                            type="button"
                            className="btn-ghost"
                            onClick={() => void handleRevokeKey(k.key_id)}
                          >
                            <Trash2 size={13} /> Revoke
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Client API Usage Summary</h3>
              <p className="card-subtitle">
                Request volume, scored predictions, HTTP errors, and latency per client.
              </p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="history-table">
              <thead>
                <tr>
                  <th>Client</th>
                  <th>Requests</th>
                  <th>Predictions</th>
                  <th>Errors</th>
                  <th>Avg Latency</th>
                </tr>
              </thead>
              <tbody>
                {usage.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="empty-table">
                      No client traffic recorded yet.
                    </td>
                  </tr>
                ) : (
                  usage.map((u) => (
                    <tr key={u.client_id}>
                      <td><strong>{u.client_name}</strong></td>
                      <td className="mono">{u.total_requests}</td>
                      <td className="mono">{u.total_predictions}</td>
                      <td className="mono">{u.error_requests}</td>
                      <td className="mono">{u.avg_latency_ms.toFixed(1)} ms</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
