import "@testing-library/jest-dom";
import React from "react";
import { render, screen } from "@testing-library/react";
import { JobCard } from "./JobCard";

jest.mock("@/lib/bookmarks", () => ({
  isBookmarked: jest.fn().mockReturnValue(false),
  loadBookmarks: jest.fn().mockResolvedValue(undefined),
  toggleBookmark: jest.fn().mockReturnValue("saved"),
}));

jest.mock("@/lib/company-reviews", () => ({
  getCompanyData: jest.fn().mockReturnValue(new Promise(() => {})),
}));

jest.mock("@/components/Toast", () => ({
  toast: jest.fn(),
}));

jest.mock("lucide-react", () => ({
  MapPin: () => null,
  ExternalLink: () => null,
  Bookmark: () => null,
  ChevronDown: () => null,
  ChevronUp: () => null,
  Info: () => null,
  Loader2: () => null,
}));

jest.mock("@/lib/job-meta", () => ({
  getJobMeta: jest.fn().mockReturnValue({
    jobType: "Remote",
    salaryLpa: 18,
    experienceLevel: "3-5 yrs",
    location: "Bangalore",
  }),
}));

const baseProps = {
  id: 1,
  title: "Software Engineer",
  company: "TechCorp",
  location: "Bangalore",
  matchScore: 85,
};

describe("JobCard", () => {
  it("renders the job title", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText("Software Engineer")).toBeInTheDocument();
  });

  it("renders salary from job-meta when the posting provides it", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText(/₹18 LPA/)).toBeInTheDocument();
  });

  it("renders the job type from job-meta", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText("Remote")).toBeInTheDocument();
  });

  it("renders the experience level from job-meta", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText("3-5 yrs")).toBeInTheDocument();
  });

  it("shows the posting metadata label", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText("Posting")).toBeInTheDocument();
  });

  it("has a tooltip explaining metadata comes from the posting", () => {
    const { container } = render(<JobCard {...baseProps} />);
    const row = container.querySelector('[title="Only data provided by the job posting is shown"]');
    expect(row).not.toBeNull();
  });

  it("renders the company name", () => {
    render(<JobCard {...baseProps} />);
    expect(screen.getByText("TechCorp")).toBeInTheDocument();
  });

  it("renders the match score percentage", () => {
    render(<JobCard {...baseProps} matchScore={72} />);
    expect(screen.getByText("72%")).toBeInTheDocument();
  });

  it("applies green color class when match score is >= 70", () => {
    const { container } = render(<JobCard {...baseProps} matchScore={80} />);
    expect(container.querySelector(".text-green-500")).not.toBeNull();
  });

  it("applies orange color class when match score is 40–69", () => {
    const { container } = render(<JobCard {...baseProps} matchScore={55} />);
    expect(container.querySelector(".text-orange-500")).not.toBeNull();
  });

  it("applies red color class when match score is < 40", () => {
    const { container } = render(<JobCard {...baseProps} matchScore={20} />);
    expect(container.querySelector(".text-red-500")).not.toBeNull();
  });
});
