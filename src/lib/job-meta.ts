export type JobType = "Remote" | "Hybrid" | "On-site" | "Not specified";
export type ExperienceLevel = "Fresher" | "1-3 yrs" | "3-5 yrs" | "5+ yrs" | "Not specified";

export interface JobMeta {
  jobType: JobType;
  salaryLpa: number | null;       // in LPA (lakhs per annum), null when not provided by the posting
  experienceLevel: ExperienceLevel;
  location: string;
}

export interface JobMetaSource {
  id?: number;
  jobType?: string | null;
  type?: string | null;
  workMode?: string | null;
  employmentType?: string | null;
  salaryLpa?: number | string | null;
  salary?: number | string | null;
  salaryRange?: string | null;
  experienceLevel?: string | null;
  experience?: string | null;
  location?: string | null;
}

const NOT_SPECIFIED = "Not specified";

function normalizeJobType(value?: string | null): JobType {
  const text = value?.trim().toLowerCase();
  if (!text) return NOT_SPECIFIED;
  if (text.includes("remote")) return "Remote";
  if (text.includes("hybrid")) return "Hybrid";
  if (text.includes("on-site") || text.includes("onsite") || text.includes("office")) return "On-site";
  return NOT_SPECIFIED;
}

function normalizeExperience(value?: string | null): ExperienceLevel {
  const text = value?.trim().toLowerCase();
  if (!text) return NOT_SPECIFIED;
  if (text.includes("fresher") || text.includes("entry") || text.includes("intern")) return "Fresher";
  if (text.includes("1-3") || text.includes("1 to 3")) return "1-3 yrs";
  if (text.includes("3-5") || text.includes("3 to 5")) return "3-5 yrs";
  if (text.includes("5+") || text.includes("5 plus") || text.includes("senior")) return "5+ yrs";
  return NOT_SPECIFIED;
}

function normalizeSalary(value?: number | string | null): number | null {
  if (typeof value === "number" && Number.isFinite(value) && value > 0) return value;
  if (typeof value !== "string") return null;

  const match = value.match(/\d+(?:\.\d+)?/);
  if (!match) return null;

  const salary = Number(match[0]);
  return Number.isFinite(salary) && salary > 0 ? salary : null;
}

export function getJobMeta(jobOrId: JobMetaSource | number): JobMeta {
  const job = typeof jobOrId === "number" ? {} : jobOrId;
  const location = job.location?.trim() || NOT_SPECIFIED;
  const jobType = normalizeJobType(job.jobType ?? job.type ?? job.workMode ?? job.employmentType ?? location);
  const salaryLpa = normalizeSalary(job.salaryLpa ?? job.salary ?? job.salaryRange);
  const experienceLevel = normalizeExperience(job.experienceLevel ?? job.experience);

  return {
    jobType,
    salaryLpa,
    experienceLevel,
    location,
  };
}
