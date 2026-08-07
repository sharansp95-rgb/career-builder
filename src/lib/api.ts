import axios from "axios";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5001",
  timeout: 90_000,
  // withCredentials sends the HttpOnly auth_token cookie on every request.
  // The backend reads it in require_auth; no Authorization header is needed.
  withCredentials: true,
});

// On 401, the session is expired or the user no longer exists in the DB.
// Clear local auth state and redirect to login so they can start fresh.
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("user_profile");
      localStorage.removeItem("userRole");
      document.cookie = "user_profile=; max-age=0; path=/";
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export default api;
