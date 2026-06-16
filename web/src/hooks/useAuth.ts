import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
import { queryClient } from "../lib/queryClient";
import { tokenStore } from "../lib/tokenStore";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  org_id: string;
}

interface AuthState {
  user: AuthUser | null;
  isAuthenticated: boolean;
}

export function useAuth() {
  const [state, setState] = useState<AuthState>({ user: null, isAuthenticated: false });

  const logout = useCallback(() => {
    tokenStore.clearTokens();
    queryClient.clear();
    setState({ user: null, isAuthenticated: false });
  }, []);

  useEffect(() => {
    const handler = () => logout();
    window.addEventListener("auth:logout", handler);
    return () => window.removeEventListener("auth:logout", handler);
  }, [logout]);

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await api.post<{
      access_token: string;
      refresh_token: string;
    }>("/api/v1/auth/login", { email, password });

    tokenStore.setTokens(data.access_token, data.refresh_token);

    const { data: me } = await api.get<AuthUser>("/api/v1/auth/me");
    setState({ user: me, isAuthenticated: true });
  }, []);

  const register = useCallback(
    async (org_name: string, email: string, password: string, full_name: string) => {
      const { data } = await api.post<{
        access_token: string;
        refresh_token: string;
      }>("/api/v1/auth/register", { org_name, email, password, full_name });

      tokenStore.setTokens(data.access_token, data.refresh_token);

      const { data: me } = await api.get<AuthUser>("/api/v1/auth/me");
      setState({ user: me, isAuthenticated: true });
    },
    [],
  );

  return { ...state, login, logout, register };
}
