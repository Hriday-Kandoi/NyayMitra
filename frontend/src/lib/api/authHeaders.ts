import { auth } from "@/lib/firebase";

/**
 * Authorization header with the signed-in user's Firebase ID token.
 * Empty when Firebase is not configured (local demo mode) or nobody is signed in;
 * the backend then decides whether the route is allowed.
 */
export async function authHeaders(): Promise<Record<string, string>> {
  const user = auth?.currentUser;
  if (!user) return {};
  const token = await user.getIdToken();
  return { Authorization: `Bearer ${token}` };
}

export async function jsonAuthHeaders(): Promise<Record<string, string>> {
  return { "Content-Type": "application/json", ...(await authHeaders()) };
}
