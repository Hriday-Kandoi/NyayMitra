import { ChatMessage, ChatRequest, AIAnalysis, ApiResponse } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Get chat history for a case
 */
export async function getChatHistory(caseId: string): Promise<ChatMessage[]> {
  const response = await fetch(`${API_BASE}/api/chat/history/${caseId}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch chat history: ${response.statusText}`);
  }

  const data: ApiResponse<ChatMessage[]> = await response.json();
  return data.data || [];
}

/**
 * Get AI analysis for a case
 */
export async function getAIAnalysis(caseId: string): Promise<AIAnalysis> {
  const response = await fetch(`${API_BASE}/api/ai/analyze/${caseId}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(`Failed to get analysis: ${response.statusText}`);
  }

  const data: ApiResponse<AIAnalysis> = await response.json();
  if (!data.data) {
    throw new Error("No analysis data returned");
  }

  return data.data;
}

/**
 * Send a message to the AI advisor and stream the answer.
 * The backend replies with text/plain chunks, so the body is read with a
 * stream reader (calling response.json() on it fails).
 * Resolves with the full answer once the stream ends.
 */
export async function streamChat(
  request: ChatRequest,
  onChunk: (chunk: string) => void,
  signal?: AbortSignal
): Promise<string> {
  const response = await fetch(`${API_BASE}/ai/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
    signal,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body: { detail?: string } = await response.json();
      if (body.detail) detail = body.detail;
    } catch {
      // body was not JSON; keep statusText
    }
    throw new Error(`AI advisor unavailable: ${detail}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error("Response body not readable");
  }

  const decoder = new TextDecoder();
  let full = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    const chunk = decoder.decode(value, { stream: true });
    if (chunk) {
      full += chunk;
      onChunk(chunk);
    }
  }
  const rest = decoder.decode();
  if (rest) {
    full += rest;
    onChunk(rest);
  }
  return full;
}
