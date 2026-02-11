import type { LinkedInProfile, ApiResponse, ProfileSummary } from "./types";

const API_BASE_URL = "http://localhost:8000/api/v1";

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async getToken(): Promise<string | null> {
    return new Promise((resolve) => {
      chrome.storage.local.get(["access_token"], (result) => {
        resolve(result.access_token ?? null);
      });
    });
  }

  private async request<T>(
    path: string,
    options: RequestInit = {}
  ): Promise<T> {
    const token = await this.getToken();
    if (!token) {
      throw new Error("Not authenticated");
    }

    const url = `${this.baseUrl}${path}`;
    const response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...options.headers,
      },
    });

    if (!response.ok) {
      const errorBody = await response.text();
      throw new Error(`API error ${response.status}: ${errorBody}`);
    }

    return response.json() as Promise<T>;
  }

  async processProfile(
    profile: LinkedInProfile
  ): Promise<ApiResponse<ProfileSummary>> {
    return this.request<ApiResponse<ProfileSummary>>("/profiles/process", {
      method: "POST",
      body: JSON.stringify(profile),
    });
  }

  async getMe(): Promise<{ email: string; display_name: string }> {
    return this.request("/auth/me");
  }
}

export const apiClient = new ApiClient();
