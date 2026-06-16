import axios from "axios";
import { tokenStore } from "./tokenStore";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = tokenStore.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let _refreshPromise: Promise<string> | null = null;

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retry) {
      return Promise.reject(error);
    }
    original._retry = true;

    const refreshToken = tokenStore.getRefreshToken();
    if (!refreshToken) {
      tokenStore.clearTokens();
      window.dispatchEvent(new Event("auth:logout"));
      return Promise.reject(error);
    }

    try {
      if (!_refreshPromise) {
        _refreshPromise = axios
          .post<{ access_token: string; refresh_token: string }>(
            `${import.meta.env.VITE_API_URL ?? ""}/api/v1/auth/refresh`,
            { refresh_token: refreshToken },
          )
          .then((r) => r.data.access_token)
          .finally(() => {
            _refreshPromise = null;
          });
      }
      const newAccess = await _refreshPromise;
      tokenStore.setTokens(newAccess, refreshToken);
      original.headers.Authorization = `Bearer ${newAccess}`;
      return api(original);
    } catch {
      tokenStore.clearTokens();
      window.dispatchEvent(new Event("auth:logout"));
      return Promise.reject(error);
    }
  },
);
