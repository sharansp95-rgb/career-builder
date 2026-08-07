import api from "@/lib/api";

export interface BookmarkedJob {
  id: number;
  title: string;
  company: string;
  location: string;
  matchScore: number;
  source?: string;
  description?: string;
  applyUrl?: string;
}

// Module-level cache so we only hit the API once per session.
// Multiple JobCard mounts deduplicate via the _loading promise.
let _cache: Set<number> | null = null;
let _loading: Promise<void> | null = null;

export async function loadBookmarks(): Promise<void> {
  if (_cache !== null) return;
  if (_loading) return _loading;

  _loading = api
    .get("/api/bookmarks", { params: { per_page: 100 } })
    .then((res) => {
      const data = res.data?.data || res.data;
      const rows: { job_id: number }[] = data?.bookmarks ?? [];
      _cache = new Set(rows.map((b) => Number(b.job_id)));
    })
    .catch(() => {
      _cache = new Set();
    })
    .finally(() => {
      _loading = null;
    });

  return _loading;
}

export function isBookmarked(id: number): boolean {
  return _cache?.has(id) ?? false;
}

export async function toggleBookmark(job: BookmarkedJob): Promise<"saved" | "removed"> {
  await loadBookmarks();
  const alreadySaved = _cache!.has(job.id);

  if (alreadySaved) {
    await api.delete(`/api/bookmarks/${job.id}`);
    _cache!.delete(job.id);
    return "removed";
  } else {
    await api.post("/api/bookmarks", job);
    _cache!.add(job.id);
    return "saved";
  }
}

export interface PaginatedBookmarks {
  bookmarks: BookmarkedJob[];
  pagination: {
    page: number;
    per_page: number;
    total: number;
    total_pages: number;
    has_more: boolean;
  };
}

export async function getBookmarks(page = 1, perPage = 20): Promise<PaginatedBookmarks> {
  const res = await api.get("/api/bookmarks", { params: { page, per_page: perPage } });
  const data = res.data?.data || res.data;
  const rows: { job_id: number; job_title: string; company: string }[] =
    data?.bookmarks ?? [];
  // Refresh the cache to stay in sync
  _cache = new Set(rows.map((b) => Number(b.job_id)));
  const bookmarks = rows.map((b) => ({
    id: Number(b.job_id),
    title: b.job_title,
    company: b.company,
    location: "",
    matchScore: 0,
  }));
  return {
    bookmarks,
    pagination: data?.pagination ?? {
      page,
      per_page: perPage,
      total: bookmarks.length,
      total_pages: 1,
      has_more: false,
    },
  };
}

// Call this on logout so the next user starts with a clean cache.
export function invalidateBookmarkCache(): void {
  _cache = null;
  _loading = null;
}
