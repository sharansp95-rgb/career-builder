import { getJobMeta } from "./job-meta";

describe("getJobMeta", () => {
  it("does not synthesize metadata from a job id", () => {
    expect(getJobMeta(42)).toEqual({
      jobType: "Not specified",
      salaryLpa: null,
      experienceLevel: "Not specified",
      location: "Not specified",
    });
  });

  it("normalizes metadata that is present on the job object", () => {
    expect(getJobMeta({
      id: 1,
      location: "Remote",
      salaryRange: "12-18 LPA",
      experience: "3-5 years",
    })).toEqual({
      jobType: "Remote",
      salaryLpa: 12,
      experienceLevel: "3-5 yrs",
      location: "Remote",
    });
  });
});
