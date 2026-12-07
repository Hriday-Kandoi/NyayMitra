import { authHeaders } from "@/lib/api/authHeaders";
import { PrecedentSearchResponse } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Court judgments related to a question or case. */
export async function searchPrecedents(query: string, limit = 5): Promise<PrecedentSearchResponse> {
  const params = new URLSearchParams({ q: query, limit: String(limit) });
  const response = await fetch(`${API_BASE}/precedents/search?${params}`, {
    headers: await authHeaders(),
  });
  if (!response.ok) {
    throw new Error(`Could not search judgments: ${response.statusText}`);
  }
  return (await response.json()) as PrecedentSearchResponse;
}
