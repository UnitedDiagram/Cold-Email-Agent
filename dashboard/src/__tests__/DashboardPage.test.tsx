import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { DashboardPage } from "../pages/DashboardPage";

vi.mock("../hooks/useAuth", () => ({
  useAuth: () => ({
    user: {
      id: "test-id",
      email: "test@example.com",
      display_name: "Test User",
      tenant_id: "tenant-id",
    },
    loading: false,
    login: vi.fn(),
    logout: vi.fn(),
    handleCallback: vi.fn(),
  }),
}));

describe("DashboardPage", () => {
  it("renders welcome message with user name", () => {
    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    expect(screen.getByText(/Welcome, Test User/)).toBeInTheDocument();
  });

  it("renders how it works section", () => {
    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    expect(screen.getByText("How It Works")).toBeInTheDocument();
  });

  it("renders status section", () => {
    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    expect(screen.getByText("Status")).toBeInTheDocument();
    expect(screen.getByText("Extension")).toBeInTheDocument();
    expect(screen.getByText("Email Generation")).toBeInTheDocument();
  });
});
