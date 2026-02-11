import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { LoginPage } from "../pages/LoginPage";

// Mock the useAuth hook
vi.mock("../hooks/useAuth", () => ({
  useAuth: () => ({
    user: null,
    loading: false,
    login: vi.fn(),
    logout: vi.fn(),
    handleCallback: vi.fn(),
  }),
}));

describe("LoginPage", () => {
  it("renders the title", () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    expect(screen.getByText("Cold Email Agent")).toBeInTheDocument();
  });

  it("renders the sign-in button", () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    expect(screen.getByText("Sign in with Microsoft")).toBeInTheDocument();
  });

  it("renders the subtitle description", () => {
    render(
      <BrowserRouter>
        <LoginPage />
      </BrowserRouter>
    );

    expect(
      screen.getByText(/Generate personalized cold emails/)
    ).toBeInTheDocument();
  });
});
