import "@testing-library/jest-dom";
import React from "react";
import { render, screen } from "@testing-library/react";
import { useRouter } from "next/navigation";
import AuthGuard from "./AuthGuard";
import { isLoggedIn, getUserProfile } from "@/lib/auth";

jest.mock("next/navigation", () => ({
  useRouter: jest.fn(),
}));

jest.mock("@/lib/auth", () => ({
  isLoggedIn: jest.fn(),
  getUserProfile: jest.fn(),
}));

const mockReplace = jest.fn();

beforeEach(() => {
  jest.clearAllMocks();
  (useRouter as jest.Mock).mockReturnValue({ replace: mockReplace });
});

describe("AuthGuard", () => {
  it("redirects unauthenticated users to /login", () => {
    (isLoggedIn as jest.Mock).mockReturnValue(false);
    render(
      <AuthGuard>
        <div>Protected</div>
      </AuthGuard>
    );
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });

  it("renders children for an authenticated user with no required role", async () => {
    (isLoggedIn as jest.Mock).mockReturnValue(true);
    (getUserProfile as jest.Mock).mockReturnValue({ role: "job_seeker" });
    render(
      <AuthGuard>
        <div>Dashboard</div>
      </AuthGuard>
    );
    expect(await screen.findByText("Dashboard")).toBeInTheDocument();
  });

  it("redirects to /unauthorized when role does not match", () => {
    (isLoggedIn as jest.Mock).mockReturnValue(true);
    (getUserProfile as jest.Mock).mockReturnValue({ role: "job_seeker" });
    render(
      <AuthGuard requiredRole="recruiter">
        <div>Recruiter Only</div>
      </AuthGuard>
    );
    expect(mockReplace).toHaveBeenCalledWith("/unauthorized");
  });

  it("allows access when required role matches the user role", async () => {
    (isLoggedIn as jest.Mock).mockReturnValue(true);
    (getUserProfile as jest.Mock).mockReturnValue({ role: "recruiter" });
    render(
      <AuthGuard requiredRole="recruiter">
        <div>Recruiter Area</div>
      </AuthGuard>
    );
    expect(await screen.findByText("Recruiter Area")).toBeInTheDocument();
  });

  it("renders null (loading state) before the auth effect completes for unauthenticated user", () => {
    (isLoggedIn as jest.Mock).mockReturnValue(false);
    const { container } = render(
      <AuthGuard>
        <div>Hidden</div>
      </AuthGuard>
    );
    // Component returns null while redirect is in flight
    expect(container.firstChild).toBeNull();
  });
});
