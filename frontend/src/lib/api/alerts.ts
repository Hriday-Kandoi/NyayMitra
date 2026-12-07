import { jsonAuthHeaders } from "@/lib/api/authHeaders";
import { AlertSettings } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function detail(response: Response): Promise<string> {
  try {
    const body: { detail?: unknown } = await response.json();
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // ignore
  }
  return response.statusText;
}

export async function getAlertSettings(): Promise<AlertSettings> {
  const response = await fetch(`${API_BASE}/alerts/settings`, { headers: await jsonAuthHeaders() });
  if (!response.ok) throw new Error(await detail(response));
  return (await response.json()) as AlertSettings;
}

export async function saveAlertSettings(settings: AlertSettings): Promise<AlertSettings> {
  const response = await fetch(`${API_BASE}/alerts/settings`, {
    method: "PUT",
    headers: await jsonAuthHeaders(),
    body: JSON.stringify(settings),
  });
  if (!response.ok) throw new Error(await detail(response));
  return (await response.json()) as AlertSettings;
}
