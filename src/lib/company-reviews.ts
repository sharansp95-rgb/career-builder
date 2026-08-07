export interface CompanyReview {
  author: string;
  text: string;
  rating: number;
}

export interface CompanyData {
  rating: number;
  reviewCount: number;
  reviews: CompanyReview[];
}

// Module-level cache — prevents duplicate API calls for the same company within a session.
const _cache = new Map<string, CompanyData | null>();

/** Fetches live reviews for a company from the backend. Returns null if none found. */
export async function getCompanyData(company: string): Promise<CompanyData | null> {
  if (_cache.has(company)) return _cache.get(company)!;

  try {
    const { default: api } = await import("@/lib/api");
    const res = await api.get(`/api/reviews/${encodeURIComponent(company)}`);
    const d = res.data?.data || res.data;

    if (!d || !Array.isArray(d.reviews) || d.reviews.length === 0) {
      _cache.set(company, null);
      return null;
    }

    const result: CompanyData = {
      rating: d.rating ?? 0,
      reviewCount: d.reviewCount ?? d.reviews.length,
      reviews: d.reviews.map((r: { reviewer_name: string; review_text: string; rating: number }) => ({
        author: r.reviewer_name,
        text: r.review_text,
        rating: r.rating,
      })),
    };
    _cache.set(company, result);
    return result;
  } catch {
    _cache.set(company, null);
    return null;
  }
}
