import { authHeaders } from "@/lib/api/authHeaders";
import { DocumentSummaryResponse, SummaryLanguage } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024;
export const ACCEPTED_TYPES = ["application/pdf", "image/png", "image/jpeg", "image/webp"];

/** Upload a legal document and get a plain-language summary. */
export async function summarizeDocument(
  file: File,
  language: SummaryLanguage
): Promise<DocumentSummaryResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("language", language);

  const response = await fetch(`${API_BASE}/documents/summarize`, {
    method: "POST",
    headers: await authHeaders(),
    body: form,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body: { detail?: unknown } = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // keep statusText
    }
    throw new Error(detail || "Could not summarise the document");
  }

  return (await response.json()) as DocumentSummaryResponse;
}
