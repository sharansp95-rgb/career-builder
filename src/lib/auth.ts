export interface UserProfile {
  id?: number;
  name: string;
  email: string;
  role: "job_seeker" | "recruiter" | null;
  picture?: string;
}

const PROFILE_KEY = "user_profile";
const COOKIE_NAME = "user_profile";

function isBrowser() {
  return typeof window !== "undefined";
}

export function getUserProfile(): UserProfile | null {
  if (!isBrowser()) return null;
  try {
    const raw = localStorage.getItem(PROFILE_KEY);
    return raw ? (JSON.parse(raw) as UserProfile) : null;
  } catch {
    return null;
  }
}

// JWT is stored only in the HttpOnly cookie set by the backend.
// This function always returns null; it exists for backward-compat imports.
export function getStoredToken(): string | null {
  return null;
}

export function isLoggedIn(): boolean {
  // Auth is established by the HttpOnly cookie; presence of the profile
  // in localStorage indicates the user has completed a login flow.
  return !!getUserProfile();
}

export function storeAuth(token: string, profile: UserProfile): void {
  if (!isBrowser()) return;
  // Do NOT store the JWT in localStorage — it lives only in the HttpOnly cookie
  // that the backend sets. Storing it here would expose it to XSS.
  void token; // token is set as an HttpOnly cookie by the server response
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
  document.cookie = `${COOKIE_NAME}=${encodeURIComponent(JSON.stringify(profile))}; path=/; max-age=604800; SameSite=Lax`;
}

export async function logout(): Promise<void> {
  if (!isBrowser()) return;
  try {
    await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5001"}/api/auth/logout`, {
      method: "POST",
      credentials: "include",
    });
  } catch {
    // Best-effort — continue with client-side cleanup
  }
  localStorage.removeItem(PROFILE_KEY);
  localStorage.removeItem("userRole");
  localStorage.removeItem("chatbot_history"); // clear persisted chatbot history on logout
  document.cookie = `${COOKIE_NAME}=; max-age=0; path=/`;
  window.location.href = "/login";
}

export function getRedirectForRole(role: string | null | undefined): string {
  if (role === "recruiter")  return "/recruiter";
  if (role === "job_seeker") return "/upload";
  return "/select-role";
}
