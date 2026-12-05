import type {
  AdminPredictionItem,
  APIKeyMetadataItem,
  ClientUsageSummary,
  CreateAPIKeyResponse,
  CustomerFeatures,
  DriftReportResponse,
  HealthResponse,
  LivePerformanceResponse,
  PredictionHistoryListResponse,
  PredictionResponse,
  RegistryModelItem,
} from "../types/retainai";

/**
 * Browser-safe API client talking strictly to the same-origin /bff/* proxy.
 * Zero API keys or admin credentials exist anywhere in browser code.
 */

export class ApiClientError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail)) {
      return data.detail
        .map((d: { loc?: unknown[]; msg?: string }) =>
          `${Array.isArray(d.loc) ? d.loc.join(".") : "field"}: ${d.msg ?? "invalid"}`
        )
        .join("; ");
    }
    return `Request failed with HTTP ${response.status}`;
  } catch {
    return `Request failed with HTTP ${response.status}`;
  }
}

export async function fetchHealth(): Promise<HealthResponse> {
  try {
    const resp = await fetch("/bff/health");
    if (!resp.ok) {
      return { status: resp.status === 503 ? "degraded" : "offline" };
    }
    return (await resp.json()) as HealthResponse;
  } catch {
    return { status: "offline" };
  }
}

export async function submitPrediction(
  payload: CustomerFeatures
): Promise<PredictionResponse> {
  const resp = await fetch("/bff/predictions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    throw new ApiClientError(await parseErrorMessage(resp), resp.status);
  }
  return (await resp.json()) as PredictionResponse;
}

export async function fetchPredictionHistory(
  limit = 50
): Promise<PredictionHistoryListResponse> {
  const resp = await fetch(`/bff/predictions?limit=${limit}&offset=0`);
  if (!resp.ok) {
    throw new ApiClientError(await parseErrorMessage(resp), resp.status);
  }
  return (await resp.json()) as PredictionHistoryListResponse;
}

async function adminRequest<T>(
  path: string,
  adminToken: string,
  options: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    Authorization: `Bearer ${adminToken}`,
    ...(options.body ? { "Content-Type": "application/json" } : {}),
  };
  const resp = await fetch(`/bff/admin/${path}`, { ...options, headers });
  if (!resp.ok) {
    throw new ApiClientError(await parseErrorMessage(resp), resp.status);
  }
  return (await resp.json()) as T;
}

export function fetchAdminModels(adminToken: string): Promise<RegistryModelItem[]> {
  return adminRequest<RegistryModelItem[]>("models", adminToken);
}

export function activateAdminModel(
  adminToken: string,
  version: string,
  threshold?: number
): Promise<RegistryModelItem> {
  return adminRequest<RegistryModelItem>("models/activate", adminToken, {
    method: "POST",
    body: JSON.stringify({ version, threshold }),
  });
}

export function fetchAdminPerformance(
  adminToken: string
): Promise<LivePerformanceResponse> {
  return adminRequest<LivePerformanceResponse>("performance", adminToken);
}

export function fetchAdminDrift(
  adminToken: string
): Promise<DriftReportResponse> {
  return adminRequest<DriftReportResponse>("drift-report?window=200", adminToken);
}

export function fetchAdminUsage(
  adminToken: string
): Promise<{ clients: ClientUsageSummary[] }> {
  return adminRequest<{ clients: ClientUsageSummary[] }>("usage", adminToken);
}

export function fetchAdminKeys(
  adminToken: string
): Promise<APIKeyMetadataItem[]> {
  return adminRequest<APIKeyMetadataItem[]>("api-keys", adminToken);
}

export function createAdminKey(
  adminToken: string,
  payload: { client_name: string; contact_email?: string; key_label: string }
): Promise<CreateAPIKeyResponse> {
  return adminRequest<CreateAPIKeyResponse>("api-keys", adminToken, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function revokeAdminKey(
  adminToken: string,
  keyId: number
): Promise<{ key_id: number; is_active: boolean }> {
  return adminRequest<{ key_id: number; is_active: boolean }>(
    `api-keys/${keyId}`,
    adminToken,
    { method: "DELETE" }
  );
}

export function fetchAdminPredictions(
  adminToken: string,
  limit = 40
): Promise<AdminPredictionItem[]> {
  return adminRequest<AdminPredictionItem[]>(
    `predictions?limit=${limit}`,
    adminToken
  );
}

export function recordPredictionOutcome(
  adminToken: string,
  requestId: string,
  actualChurn: "Yes" | "No"
): Promise<AdminPredictionItem> {
  return adminRequest<AdminPredictionItem>(
    `predictions/${requestId}/outcome`,
    adminToken,
    {
      method: "PATCH",
      body: JSON.stringify({ actual_churn: actualChurn }),
    }
  );
}
