import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";

// Mock localStorage
const mockStorage: Record<string, string> = {};

vi.stubGlobal("localStorage", {
  getItem: (key: string) => mockStorage[key] ?? null,
  setItem: (key: string, value: string) => {
    mockStorage[key] = value;
  },
  removeItem: (key: string) => {
    delete mockStorage[key];
  },
});

// Must import after mocking
const { apiClient } = await import("../services/api");

describe("ApiClient", () => {
  beforeEach(() => {
    // Clear any stored tokens
    Object.keys(mockStorage).forEach((key) => delete mockStorage[key]);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("getLoginUrl calls the correct endpoint", async () => {
    const mockResponse = { authorization_url: "https://login.microsoft.com/..." };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: () => Promise.resolve(mockResponse),
      })
    );

    const result = await apiClient.getLoginUrl();
    expect(result.authorization_url).toContain("login.microsoft.com");
    expect(fetch).toHaveBeenCalledWith(
      "/api/v1/auth/login",
      expect.objectContaining({ headers: expect.any(Object) })
    );
  });

  it("exchangeCode sends code in POST body", async () => {
    const mockResponse = { access_token: "test-token-123" };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: () => Promise.resolve(mockResponse),
      })
    );

    const result = await apiClient.exchangeCode("auth-code-xyz");
    expect(result.access_token).toBe("test-token-123");

    const fetchCall = vi.mocked(fetch).mock.calls[0];
    expect(fetchCall?.[0]).toBe("/api/v1/auth/callback");
    const body = JSON.parse((fetchCall?.[1]?.body as string) ?? "{}");
    expect(body.code).toBe("auth-code-xyz");
  });

  it("throws on non-OK response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        text: () => Promise.resolve("Unauthorized"),
      })
    );

    await expect(apiClient.getLoginUrl()).rejects.toThrow("API error 401");
  });
});
