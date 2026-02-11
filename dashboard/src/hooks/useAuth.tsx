import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiClient } from "../services/api";

interface UserInfo {
  id: string;
  email: string;
  display_name: string;
  tenant_id: string;
}

interface AuthContextValue {
  user: UserInfo | null;
  loading: boolean;
  login: () => Promise<void>;
  logout: () => void;
  handleCallback: (code: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const TOKEN_KEY = "cea_access_token";

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) {
      apiClient
        .getMe(token)
        .then(setUser)
        .catch(() => localStorage.removeItem(TOKEN_KEY))
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  // Handle OAuth callback on page load
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code");
    if (code) {
      handleCallback(code);
      // Clean URL
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);

  const login = useCallback(async () => {
    const { authorization_url } = await apiClient.getLoginUrl();
    window.location.href = authorization_url;
  }, []);

  const handleCallback = async (code: string) => {
    setLoading(true);
    try {
      const { access_token } = await apiClient.exchangeCode(code);
      localStorage.setItem(TOKEN_KEY, access_token);
      const userInfo = await apiClient.getMe(access_token);
      setUser(userInfo);
    } catch (error) {
      console.error("Auth callback failed:", error);
      localStorage.removeItem(TOKEN_KEY);
    } finally {
      setLoading(false);
    }
  };

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, handleCallback }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
