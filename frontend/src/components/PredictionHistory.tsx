import { useMemo, useState } from "react";
import { RefreshCw, Search } from "lucide-react";
import type { PredictionHistoryItem } from "../types/retainai";

interface PredictionHistoryProps {
  items: PredictionHistoryItem[];
  total: number;
  isLoading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function PredictionHistory({
  items,
  total,
  isLoading,
  error,
  onRefresh,
}: PredictionHistoryProps) {
  const [query, setQuery] = useState("");
  const [filterChurn, setFilterChurn] = useState<"ALL" | "Yes" | "No">("ALL");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((item) => {
      if (filterChurn !== "ALL" && item.churn !== filterChurn) {
        return false;
      }
      if (!q) return true;
      return (
        item.request_id.toLowerCase().includes(q) ||
        (item.feature_summary.Contract ?? "").toLowerCase().includes(q) ||
        (item.feature_summary.InternetService ?? "").toLowerCase().includes(q) ||
        (item.feature_summary.PaymentMethod ?? "").toLowerCase().includes(q)
      );
    });
  }, [items, query, filterChurn]);

  const kpis = useMemo(() => {
    if (items.length === 0) {
      return { churnRate: 0, avgProb: 0, avgLatency: 0 };
    }
    const churnCount = items.filter((i) => i.churn === "Yes").length;
    const sumProb = items.reduce((acc, i) => acc + i.churn_probability, 0);
    const sumLat = items.reduce((acc, i) => acc + i.latency_ms, 0);
    return {
      churnRate: (churnCount / items.length) * 100,
      avgProb: (sumProb / items.length) * 100,
      avgLatency: sumLat / items.length,
    };
  }, [items]);

  return (
    <div className="history-stack">
      <div className="kpi-grid">
        <div className="card kpi-card">
          <span className="kpi-label">Total Stored Predictions</span>
          <span className="kpi-value mono">{total}</span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">Flagged Churn Share</span>
          <span className="kpi-value mono">{kpis.churnRate.toFixed(1)}%</span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">Mean Churn Probability</span>
          <span className="kpi-value mono">{kpis.avgProb.toFixed(1)}%</span>
        </div>
        <div className="card kpi-card">
          <span className="kpi-label">Mean Inference Latency</span>
          <span className="kpi-value mono">{kpis.avgLatency.toFixed(1)} ms</span>
        </div>
      </div>

      <div className="card history-card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Prediction Audit History</h2>
            <p className="card-subtitle">
              Authorized prediction records persisted via FastAPI &amp; SQLAlchemy.
            </p>
          </div>
          <div className="history-controls">
            <div className="search-box">
              <Search size={14} />
              <input
                type="text"
                placeholder="Search ID, contract, internet..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>
            <select
              value={filterChurn}
              onChange={(e) =>
                setFilterChurn(e.target.value as "ALL" | "Yes" | "No")
              }
            >
              <option value="ALL">All Outcomes</option>
              <option value="Yes">Churn = Yes</option>
              <option value="No">Churn = No</option>
            </select>
            <button
              type="button"
              className="btn-ghost"
              onClick={onRefresh}
              disabled={isLoading}
            >
              <RefreshCw size={14} className={isLoading ? "spin" : ""} />
              Refresh
            </button>
          </div>
        </div>

        {error && <div className="alert-error">{error}</div>}

        <div className="table-wrap">
          <table className="history-table">
            <thead>
              <tr>
                <th>Timestamp (UTC)</th>
                <th>Request ID</th>
                <th>Contract</th>
                <th>Tenure</th>
                <th>Monthly ($)</th>
                <th>Prediction</th>
                <th>Probability</th>
                <th>Latency</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="empty-table">
                    {isLoading
                      ? "Loading prediction history..."
                      : "No matching prediction records found."}
                  </td>
                </tr>
              ) : (
                filtered.map((item) => (
                  <tr key={item.request_id}>
                    <td className="mono">
                      {new Date(item.created_at).toISOString().slice(0, 19).replace("T", " ")}
                    </td>
                    <td className="mono">{item.request_id.slice(0, 8)}…</td>
                    <td>{item.feature_summary.Contract ?? "—"}</td>
                    <td className="mono">{item.feature_summary.tenure ?? "—"}m</td>
                    <td className="mono">
                      ${Number(item.feature_summary.MonthlyCharges ?? 0).toFixed(2)}
                    </td>
                    <td>
                      <span
                        className={`status-pill ${
                          item.churn === "Yes" ? "pill-yes" : "pill-no"
                        }`}
                      >
                        {item.churn}
                      </span>
                    </td>
                    <td className="mono">
                      {(item.churn_probability * 100).toFixed(2)}%
                    </td>
                    <td className="mono">{item.latency_ms.toFixed(1)} ms</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
