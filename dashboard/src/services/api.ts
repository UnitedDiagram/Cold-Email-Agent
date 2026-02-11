import { getStoredToken } from "../hooks/useAuth";

const API_BASE = "/api/v1";

class ApiClient {
  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const token = getStoredToken();
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...((options.headers as Record<string, string>) ?? {}),
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorBody = await response.text();
      throw new Error(`API error ${response.status}: ${errorBody}`);
    }

    return response.json() as Promise<T>;
  }

  async getLoginUrl(): Promise<{ authorization_url: string }> {
    return this.request("/auth/login");
  }

  async exchangeCode(code: string): Promise<{ access_token: string }> {
    return this.request("/auth/callback", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
  }

  async getMe(token?: string): Promise<{
    id: string;
    email: string;
    display_name: string;
    tenant_id: string;
  }> {
    const headers: Record<string, string> = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return this.request("/auth/me", { headers });
  }
}

export const apiClient = new ApiClient();
