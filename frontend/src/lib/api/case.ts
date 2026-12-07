import { jsonAuthHeaders } from "@/lib/api/authHeaders";
import { Case, CaseResponse, CaseDetailResponse, UserCase, UserCaseListResponse } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Fetch case by CNR number from eCourts
 */
export async function fetchCase(cnrNumber: string): Promise<CaseResponse> {
  const response = await fetch(`${API_BASE}/case/${encodeURIComponent(cnrNumber)}`, {
    method: "GET",
    headers: await jsonAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch case: ${response.statusText}`);
  }

  const data: CaseDetailResponse = await response.json();
  if (!data.data) {
    throw new Error("No case data returned");
  }

  return data.data as CaseResponse;
}

/**
 * Cases the signed-in user tracks.
 */
export async function getTrackedCases(): Promise<UserCase[]> {
  const response = await fetch(`${API_BASE}/api/cases`, {
    method: "GET",
    headers: await jsonAuthHeaders(),
  });
  if (!response.ok) {
    throw new Error(`Failed to load your cases: ${response.statusText}`);
  }
  const data: UserCaseListResponse = await response.json();
  return data.data || [];
}

/**
 * Start tracking a case found through the eCourts lookup.
 */
export async function trackCase(found: CaseResponse): Promise<UserCase> {
  const response = await fetch(`${API_BASE}/api/cases`, {
    method: "POST",
    headers: await jsonAuthHeaders(),
    body: JSON.stringify({
      cnr_number: found.cnr_number,
      case_type: found.case_type,
      filing_number: found.filing_number,
      filing_date: found.filing_date,
      court_name: found.court_name,
      petitioner: found.petitioner,
      respondent: found.respondent,
      status: found.status,
      next_hearing_date: found.next_hearing_date ?? null,
    }),
  });
  if (!response.ok) {
    throw new Error(
      response.status === 409
        ? "You are already tracking this case"
        : response.status === 401 || response.status === 503
          ? "Sign in to track cases"
          : `Could not track this case: ${response.statusText}`
    );
  }
  return (await response.json()) as UserCase;
}

/**
 * Fetch a single case by ID
 */
export async function getCaseById(caseId: string): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    method: "GET",
    headers: await jsonAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch case: ${response.statusText}`);
  }

  const data: CaseDetailResponse = await response.json();
  if (!data.data) {
    throw new Error("No case data returned");
  }

  return data.data as Case;
}

/**
 * Create a new case
 */
export async function createCase(caseData: Omit<Case, "id" | "lastUpdated">): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/cases`, {
    method: "POST",
    headers: await jsonAuthHeaders(),
    body: JSON.stringify(caseData),
  });

  if (!response.ok) {
    throw new Error(`Failed to create case: ${response.statusText}`);
  }

  const data: CaseDetailResponse = await response.json();
  if (!data.data) {
    throw new Error("No case data returned");
  }

  return data.data as Case;
}

/**
 * Update a case
 */
export async function updateCase(caseId: string, updates: Partial<Case>): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    method: "PUT",
    headers: await jsonAuthHeaders(),
    body: JSON.stringify(updates),
  });

  if (!response.ok) {
    throw new Error(`Failed to update case: ${response.statusText}`);
  }

  const data: CaseDetailResponse = await response.json();
  if (!data.data) {
    throw new Error("No case data returned");
  }

  return data.data as Case;
}

/**
 * Delete a case
 */
export async function deleteCase(caseId: string): Promise<boolean> {
  const response = await fetch(`${API_BASE}/api/cases/${caseId}`, {
    method: "DELETE",
    headers: await jsonAuthHeaders(),
  });

  return response.ok;
}
