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
  database_connected?: boolean;
  detail?: string;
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
