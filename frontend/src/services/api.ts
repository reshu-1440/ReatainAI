import type {
  CustomerFeatures,
  HealthResponse,
  PredictionHistoryListResponse,
  PredictionResponse,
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
