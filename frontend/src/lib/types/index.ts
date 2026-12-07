// Types for NyayMitra - AI Legal Platform

/**
 * Backend Case Response (from eCourts API)
 */
export interface CaseResponse {
  cnr_number: string;
  case_type: string;
  filing_number: string;
  filing_date: string;
  registration_number?: string;
  registration_date?: string;
  court_name: string;
  court_number?: string;
  judge_name?: string;
  petitioner: string;
  respondent: string;
  status: string;
  next_hearing_date?: string;
  hearing_history?: HearingDate[];
  last_order?: string;
}

export interface HearingDate {
  date: string;
  purpose: string;
  next_date?: string;
}

/**
 * Case Information (Frontend)
 */
export interface Case {
  id: string;
  title: string;
  caseNumber: string;
  courtName: string;
  status: CaseStatus;
  description: string;
  filedDate: string;
  lastUpdated: string;
  lawyers?: string[];
  parties?: string[];
  caseType?: string;
  nextHearing?: string;
}

export type CaseStatus = "active" | "closed" | "pending" | "appeal";

/**
 * Chat Message
 */
export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  caseId?: string;
}

/**
 * API Responses
 */
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface CaseListResponse extends ApiResponse<Case[]> {}

export interface CaseDetailResponse extends ApiResponse<Case | CaseResponse> {}

export interface ChatResponse extends ApiResponse<ChatMessage> {}

/**
 * Chat Request
 */
export interface ChatHistoryItem {
  role: "user" | "assistant";
  content: string;
}

/** Body of POST /ai/chat. Field names are snake_case to match the backend. */
export interface ChatRequest {
  message: string;
  cnr_number?: string;
  conversation_history?: ChatHistoryItem[];
}

/**
 * AI Analysis Result
 */
export interface AIAnalysis {
  summary: string;
  keyPoints: string[];
  recommendations: string[];
  riskFactors?: string[];
}

/**
 * Documents (POST /documents/summarize)
 */
export type SummaryLanguage = "en" | "hi";

export interface DocumentDeadline {
  date: string | null;
  description: string;
}

export interface DocumentSummary {
  document_type: string;
  title: string;
  summary: string;
  key_points: string[];
  parties: string[];
  deadlines: DocumentDeadline[];
  next_steps: string[];
  disclaimer: string;
}

export interface DocumentSummaryResponse {
  success: boolean;
  file_name: string;
  language: SummaryLanguage;
  summary: DocumentSummary;
}

/**
 * Precedents (GET /precedents/search)
 */
export interface Precedent {
  id: string;
  title: string;
  court: string | null;
  date: string | null;
  snippet: string;
  url: string;
}

export interface PrecedentSearchResponse {
  query: string;
  source: "indiankanoon" | "sample";
  results: Precedent[];
}

/**
 * Hearing reminders (GET/PUT /alerts/settings)
 */
export interface AlertSettings {
  email_enabled: boolean;
  email: string | null;
  days_before: number[];
}

/**
 * A case the user tracks (backend: users/{uid}/cases, /api/cases). snake_case like the API.
 */
export interface UserCase {
  id: string;
  cnr_number: string;
  case_type: string;
  filing_number: string;
  filing_date: string;
  court_name: string;
  petitioner: string;
  respondent: string;
  status: string;
  next_hearing_date?: string | null;
  notes?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface UserCaseListResponse {
  success: boolean;
  count: number;
  data: UserCase[];
  error?: string | null;
}
