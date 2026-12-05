export type YesNo = "Yes" | "No";
export type InternetAddonValue = "No" | "Yes" | "No internet service";

export interface CustomerFeatures {
  gender: "Female" | "Male";
  SeniorCitizen: 0 | 1;
  Partner: YesNo;
  Dependents: YesNo;
  tenure: number;
  PhoneService: YesNo;
  MultipleLines: "No" | "Yes" | "No phone service";
  InternetService: "DSL" | "Fiber optic" | "No";
  OnlineSecurity: InternetAddonValue;
  OnlineBackup: InternetAddonValue;
  DeviceProtection: InternetAddonValue;
  TechSupport: InternetAddonValue;
  StreamingTV: InternetAddonValue;
  StreamingMovies: InternetAddonValue;
  Contract: "Month-to-month" | "One year" | "Two year";
  PaperlessBilling: YesNo;
  PaymentMethod:
    | "Bank transfer (automatic)"
    | "Credit card (automatic)"
    | "Electronic check"
    | "Mailed check";
  MonthlyCharges: number;
  TotalCharges: number;
}

export interface PredictionResponse {
  request_id: string;
  prediction: {
    churn: "Yes" | "No";
    churn_probability: number;
    threshold_used?: number;
  };
  model_version: string;
  status: "success";
}

export interface PredictionHistoryItem {
  request_id: string;
  churn: "Yes" | "No";
  churn_probability: number;
  threshold_used: number;
  model_version: string;
  latency_ms: number;
  feature_summary: {
    Contract?: string;
    InternetService?: string;
    PaymentMethod?: string;
    tenure?: number;
    MonthlyCharges?: number;
    TotalCharges?: number;
  };
  created_at: string;
}

export interface PredictionHistoryListResponse {
  total: number;
  items: PredictionHistoryItem[];
}

export interface HealthResponse {
  status: "healthy" | "degraded" | "offline";
  model_loaded?: boolean;
  model_version?: string | null;
  active_threshold?: number | null;
  database_connected?: boolean;
  detail?: string;
}

export interface RegistryModelItem {
  version: string;
  model_name: string;
  algorithm: string;
  artifact_path: string;
  threshold: number;
  val_roc_auc: number | null;
  val_pr_auc: number | null;
  val_ece: number | null;
  val_recall: number | null;
  is_active: boolean;
}

export interface LivePerformanceResponse {
  labeled_count: number;
  unlabeled_count: number;
  accuracy: number | null;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  brier_score: number | null;
  confusion_matrix: {
    tp: number;
    fp: number;
    tn: number;
    fn: number;
  };
  per_model_breakdown: Array<{
    model_version: string;
    labeled_count: number;
    accuracy: number;
    recall: number;
    precision: number;
    brier_score: number;
  }>;
}

export interface DriftReportResponse {
  status: "insufficient_data" | "healthy" | "drift_alert";
  live_sample_size: number;
  min_recommended_samples: number;
  numeric_drift: Record<
    string,
    {
      ref_mean: number;
      live_mean: number;
      mean_shift_z: number;
      psi: number;
      status: string;
    }
  >;
  categorical_drift: Record<
    string,
    {
      max_proportion_shift: number;
      status: string;
    }
  >;
  prediction_drift: {
    ref_mean_probability?: number;
    live_mean_probability?: number;
    prob_shift?: number;
    ref_positive_rate?: number;
    live_positive_rate?: number;
    positive_rate_shift?: number;
    status?: string;
  };
  retrain_recommended: boolean;
}

export interface ClientUsageSummary {
  client_id: number;
  client_name: string;
  total_requests: number;
  total_predictions: number;
  error_requests: number;
  avg_latency_ms: number;
}

export interface APIKeyMetadataItem {
  key_id: number;
  client_id: number;
  client_name: string;
  key_prefix: string;
  label: string;
  is_active: boolean;
  created_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
}

export interface CreateAPIKeyResponse {
  key_id: number;
  client_id: number;
  client_name: string;
  key_prefix: string;
  raw_api_key: string;
  label: string;
  created_at: string;
}

export interface AdminPredictionItem {
  request_id: string;
  client_name: string;
  model_version: string;
  predicted_churn: "Yes" | "No";
  churn_probability: number;
  threshold_used: number;
  actual_churn: "Yes" | "No" | null;
  outcome_recorded_at: string | null;
  latency_ms: number;
  feature_summary: {
    Contract?: string;
    InternetService?: string;
    tenure?: number;
    MonthlyCharges?: number;
  };
  created_at: string;
}

export const OPERATING_THRESHOLD = 0.11;

export const DEFAULT_CUSTOMER: CustomerFeatures = {
  gender: "Female",
  SeniorCitizen: 0,
  Partner: "No",
  Dependents: "No",
  tenure: 12,
  PhoneService: "Yes",
  MultipleLines: "No",
  InternetService: "DSL",
  OnlineSecurity: "Yes",
  OnlineBackup: "No",
  DeviceProtection: "No",
  TechSupport: "Yes",
  StreamingTV: "No",
  StreamingMovies: "No",
  Contract: "One year",
  PaperlessBilling: "No",
  PaymentMethod: "Credit card (automatic)",
  MonthlyCharges: 56.95,
  TotalCharges: 683.4,
};

export const HIGH_RISK_PRESET: CustomerFeatures = {
  gender: "Male",
  SeniorCitizen: 1,
  Partner: "No",
  Dependents: "No",
  tenure: 2,
  PhoneService: "Yes",
  MultipleLines: "Yes",
  InternetService: "Fiber optic",
  OnlineSecurity: "No",
  OnlineBackup: "No",
  DeviceProtection: "No",
  TechSupport: "No",
  StreamingTV: "Yes",
  StreamingMovies: "Yes",
  Contract: "Month-to-month",
  PaperlessBilling: "Yes",
  PaymentMethod: "Electronic check",
  MonthlyCharges: 99.65,
  TotalCharges: 199.3,
};

export const LOYAL_PRESET: CustomerFeatures = {
  gender: "Female",
  SeniorCitizen: 0,
  Partner: "Yes",
  Dependents: "Yes",
  tenure: 64,
  PhoneService: "Yes",
  MultipleLines: "Yes",
  InternetService: "DSL",
  OnlineSecurity: "Yes",
  OnlineBackup: "Yes",
  DeviceProtection: "Yes",
  TechSupport: "Yes",
  StreamingTV: "No",
  StreamingMovies: "No",
  Contract: "Two year",
  PaperlessBilling: "No",
  PaymentMethod: "Bank transfer (automatic)",
  MonthlyCharges: 64.2,
  TotalCharges: 4108.8,
};
