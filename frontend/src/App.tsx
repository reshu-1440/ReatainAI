import { useCallback, useEffect, useState } from "react";
import { BarChart3, Shield, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { AdminDashboard } from "./components/AdminDashboard";
import { CustomerForm } from "./components/CustomerForm";
import { PredictionHistory } from "./components/PredictionHistory";
import { PredictionPanel } from "./components/PredictionPanel";
import {
  fetchHealth,
  fetchPredictionHistory,
  submitPrediction,
} from "./services/api";
import {
  DEFAULT_CUSTOMER,
  type CustomerFeatures,
  type HealthResponse,
  type PredictionHistoryItem,
  type PredictionResponse,
} from "./types/retainai";

type ViewTab = "predict" | "history" | "admin";

export function App() {
  const [activeTab, setActiveTab] = useState<ViewTab>("predict");
  const [features, setFeatures] = useState<CustomerFeatures>(DEFAULT_CUSTOMER);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [predictLoading, setPredictLoading] = useState(false);
  const [predictError, setPredictError] = useState<string | null>(null);

  const [health, setHealth] = useState<HealthResponse>({ status: "offline" });
  const [historyItems, setHistoryItems] = useState<PredictionHistoryItem[]>([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const loadHealth = useCallback(async () => {
    const status = await fetchHealth();
    setHealth(status);
  }, []);

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const data = await fetchPredictionHistory(50);
      setHistoryItems(data.items);
      setHistoryTotal(data.total);
    } catch (err) {
      setHistoryError(
        err instanceof Error ? err.message : "Unable to load prediction history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadHealth();
  }, [loadHealth]);

  useEffect(() => {
    if (activeTab === "history") {
      void loadHistory();
    }
  }, [activeTab, loadHistory]);

  async function handlePredict(payload: CustomerFeatures) {
    setPredictLoading(true);
    setPredictError(null);
    try {
      const res = await submitPrediction(payload);
      setPrediction(res);
    } catch (err) {
      setPredictError(
        err instanceof Error ? err.message : "Unexpected prediction error."
      );
    } finally {
      setPredictLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark">R</div>
            <div>
              <span className="brand-name">RetainAI</span>
              <span className="brand-tag">Retention Intelligence</span>
            </div>
          </div>

          <nav className="nav-tabs" aria-label="Workspace views">
            <button
              type="button"
              className={`nav-tab ${activeTab === "predict" ? "active" : ""}`}
              onClick={() => setActiveTab("predict")}
            >
              <SlidersHorizontal size={15} />
              Risk Predictor
            </button>
            <button
              type="button"
              className={`nav-tab ${activeTab === "history" ? "active" : ""}`}
              onClick={() => setActiveTab("history")}
            >
              <BarChart3 size={15} />
              Prediction History
            </button>
            <button
              type="button"
              className={`nav-tab ${activeTab === "admin" ? "active" : ""}`}
              onClick={() => setActiveTab("admin")}
            >
              <Shield size={15} />
              Admin Console
            </button>
          </nav>

          <div className="health-status" title="API & Model Readiness">
            <span className={`dot dot-${health.status}`} />
            <span className="health-label">
              {health.status === "healthy"
                ? `API Healthy · v${health.model_version ?? "1.0.0"}`
                : health.status === "degraded"
                ? "API Degraded"
                : "API Offline"}
            </span>
            <ShieldCheck size={14} className="muted-icon" />
          </div>
        </div>
      </header>

      <main className="main-container">
        {activeTab === "predict" ? (
          <div className="predictor-grid">
            <CustomerForm
              value={features}
              onChange={setFeatures}
              onSubmit={handlePredict}
              isLoading={predictLoading}
            />
            <PredictionPanel
              result={prediction}
              features={features}
              error={predictError}
              isLoading={predictLoading}
              activeModelVersion={health.model_version}
              activeThreshold={health.active_threshold}
            />
          </div>
        ) : activeTab === "history" ? (
          <PredictionHistory
            items={historyItems}
            total={historyTotal}
            isLoading={historyLoading}
            error={historyError}
            onRefresh={() => void loadHistory()}
          />
        ) : (
          <AdminDashboard onModelUpdated={() => void loadHealth()} />
        )}
      </main>
    </div>
  );
}

export default App;
