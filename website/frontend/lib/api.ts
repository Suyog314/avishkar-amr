import type {
  BackendMetadata,
  PredictionRequestPayload,
  PredictionResponse,
} from "@/types/prediction";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ||
  "http://127.0.0.1:8000";

export async function fetchBackendMetadata(): Promise<BackendMetadata> {
  const res = await fetch(`${API_BASE_URL}/api/metadata`, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to load model metadata (${res.status})`);
  }
  return res.json();
}

export async function submitPrediction(
  payload: PredictionRequestPayload
): Promise<PredictionResponse> {
  const res = await fetch(`${API_BASE_URL}/api/predict`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    let detail = `Prediction request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        detail = errBody.detail
          .map((e: { msg?: string }) => e.msg || "Validation error")
          .join("; ");
      }
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}
