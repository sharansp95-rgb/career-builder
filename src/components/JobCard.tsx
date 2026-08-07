"use client";

import React, { useEffect, useState, useRef, memo } from "react";
import { MapPin, ExternalLink, Bookmark, ChevronDown, ChevronUp, Loader2 } from "lucide-react";
import { isBookmarked, loadBookmarks, toggleBookmark } from "@/lib/bookmarks";
import { toast } from "@/components/Toast";
import { getCompanyData, CompanyData } from "@/lib/company-reviews";
import { motion, AnimatePresence } from "framer-motion";

interface JobCardProps {
  id: number;
  title: string;
  company: string;
  location: string;
  matchScore: number;
  source?: string;
  description?: string;
  applyUrl?: string;
  matchedSkills?: string[];
  missingSkills?: string[];
  salaryLpa?: number;
  onTrack?: (job: { id: number; title: string; company: string; location: string; matchScore: number }) => void;
}

function companyColor(name: string): string {
  const palette = [
    "bg-violet-500", "bg-blue-500", "bg-orange-500", "bg-rose-500",
    "bg-teal-500", "bg-amber-500", "bg-indigo-500", "bg-cyan-500",
    "bg-pink-500", "bg-lime-600",
  ];
  const idx = [...name].reduce((a, c) => a + c.charCodeAt(0), 0) % palette.length;
  return palette[idx];
}

function StarRating({ rating, size = "sm" }: { rating: number; size?: "sm" | "xs" }) {
  const full = Math.floor(rating);
  const half = rating - full >= 0.4;
  const empty = 5 - full - (half ? 1 : 0);
  const cls = size === "xs" ? "w-3 h-3" : "w-3.5 h-3.5";
  return (
    <span className="inline-flex items-center gap-0.5">
      {Array.from({ length: full }).map((_, i) => (
        <svg key={`f${i}`} className={`${cls} text-amber-400`} fill="currentColor" viewBox="0 0 20 20">
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.286 3.967a1 1 0 00.95.69h4.172c.969 0 1.371 1.24.588 1.81l-3.375 2.452a1 1 0 00-.364 1.118l1.287 3.966c.3.922-.755 1.688-1.54 1.118l-3.375-2.452a1 1 0 00-1.175 0l-3.375 2.452c-.784.57-1.838-.196-1.54-1.118l1.287-3.966a1 1 0 00-.364-1.118L2.05 9.394c-.783-.57-.38-1.81.588-1.81h4.172a1 1 0 00.95-.69L9.049 2.927z" />
        </svg>
      ))}
      {half && (
        <svg className={`${cls} text-amber-400`} fill="currentColor" viewBox="0 0 20 20">
          <defs><linearGradient id="half"><stop offset="50%" stopColor="currentColor" /><stop offset="50%" stopColor="transparent" /></linearGradient></defs>
          <path fill="url(#half)" d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.286 3.967a1 1 0 00.95.69h4.172c.969 0 1.371 1.24.588 1.81l-3.375 2.452a1 1 0 00-.364 1.118l1.287 3.966c.3.922-.755 1.688-1.54 1.118l-3.375-2.452a1 1 0 00-1.175 0l-3.375 2.452c-.784.57-1.838-.196-1.54-1.118l1.287-3.966a1 1 0 00-.364-1.118L2.05 9.394c-.783-.57-.38-1.81.588-1.81h4.172a1 1 0 00.95-.69L9.049 2.927z" />
        </svg>
      )}
      {Array.from({ length: empty }).map((_, i) => (
        <svg key={`e${i}`} className={`${cls} text-gray-300 dark:text-gray-600`} fill="currentColor" viewBox="0 0 20 20">
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.286 3.967a1 1 0 00.95.69h4.172c.969 0 1.371 1.24.588 1.81l-3.375 2.452a1 1 0 00-.364 1.118l1.287 3.966c.3.922-.755 1.688-1.54 1.118l-3.375-2.452a1 1 0 00-1.175 0l-3.375 2.452c-.784.57-1.838-.196-1.54-1.118l1.287-3.966a1 1 0 00-.364-1.118L2.05 9.394c-.783-.57-.38-1.81.588-1.81h4.172a1 1 0 00.95-.69L9.049 2.927z" />
        </svg>
      ))}
    </span>
  );
}

// ── Score breakdown popup ──────────────────────────────────────────────────────

function ScorePopup({ matchScore, onClose }: { matchScore: number; onClose: () => void }) {
  const skillCoverage = Math.round(matchScore * 0.7);
  const semanticScore = Math.round(matchScore * 0.3);

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.85, y: -8 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.85, y: -8 }}
      transition={{ duration: 0.18 }}
      className="absolute top-full right-0 mt-2 w-60 bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-gray-100 dark:border-gray-700 p-4 z-50"
      onClick={(e) => e.stopPropagation()}
    >
      <p className="text-xs font-extrabold text-gray-500 dark:text-gray-400 uppercase tracking-widest mb-3">Score Breakdown</p>

      <div className="space-y-2 mb-3">
        <div className="flex items-center justify-between">
          <span className="text-xs text-gray-600 dark:text-gray-300 font-medium">Skill Coverage</span>
          <span className="text-xs font-bold text-blue-600 dark:text-blue-400">{skillCoverage}%</span>
        </div>
        <div className="h-1.5 w-full bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
          <div className="h-full bg-blue-500 rounded-full" style={{ width: `${skillCoverage}%` }} />
        </div>

        <div className="flex items-center justify-between mt-1">
          <span className="text-xs text-gray-600 dark:text-gray-300 font-medium">Semantic Score</span>
          <span className="text-xs font-bold text-purple-600 dark:text-purple-400">{semanticScore}%</span>
        </div>
        <div className="h-1.5 w-full bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
          <div className="h-full bg-purple-500 rounded-full" style={{ width: `${semanticScore}%` }} />
        </div>
      </div>

      <div className="border-t border-gray-100 dark:border-gray-700 pt-3">
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-xs font-bold text-gray-700 dark:text-white">Overall</span>
          <span className={`text-sm font-extrabold ${matchScore >= 70 ? "text-green-500" : matchScore >= 40 ? "text-orange-500" : "text-red-500"}`}>{matchScore}%</span>
        </div>
        <p className="text-[11px] text-gray-400 dark:text-gray-500 leading-relaxed">
          Jobs with more matching skills rank higher.
        </p>
      </div>
    </motion.div>
  );
}

export const JobCard = memo(function JobCard({
  id,
  title,
  company,
  location,
  matchScore,
  source,
  description,
  applyUrl,
  matchedSkills,
  missingSkills,
  onTrack,
}: JobCardProps) {
  const [bookmarked, setBookmarked] = useState(false);
  const [bookmarkLoading, setBookmarkLoading] = useState(false);
  const [bookmarkLabel, setBookmarkLabel] = useState<"Saved" | "Removed" | null>(null);
  const [showReviews, setShowReviews] = useState(false);
  const [showScorePopup, setShowScorePopup] = useState(false);
  const scoreRef = useRef<HTMLDivElement>(null);
  const [companyData, setCompanyData] = useState<CompanyData | null>(null);
  const [reviewLoading, setReviewLoading] = useState(true);

  const initials = company.split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

  useEffect(() => {
    loadBookmarks().then(() => setBookmarked(isBookmarked(id)));
  }, [id]);

  useEffect(() => {
    let cancelled = false;
    getCompanyData(company)
      .then(data => { if (!cancelled) { setCompanyData(data); setReviewLoading(false); } })
      .catch(() => { if (!cancelled) setReviewLoading(false); });
    return () => { cancelled = true; };
  }, [company]);

  // Close popup on outside click
  useEffect(() => {
    if (!showScorePopup) return;
    const handler = (e: MouseEvent) => {
      if (scoreRef.current && !scoreRef.current.contains(e.target as Node)) {
        setShowScorePopup(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [showScorePopup]);

  const handleBookmark = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setBookmarkLoading(true);
    try {
      const result = await toggleBookmark({ id, title, company, location, matchScore, source, description, applyUrl });
      setBookmarked(result === "saved");
      setBookmarkLabel(result === "saved" ? "Saved" : "Removed");
      toast(result === "saved" ? "Job saved!" : "Job removed!", result === "saved" ? "success" : "info");
      setTimeout(() => setBookmarkLabel(null), 1600);
    } finally {
      setBookmarkLoading(false);
    }
  };

  const scoreColor = matchScore >= 70 ? "text-green-500" : matchScore >= 40 ? "text-orange-500" : "text-red-500";

  return (
    <div className="group bg-white dark:bg-gray-800 rounded-2xl p-6 border border-gray-100 dark:border-gray-700 shadow-sm hover:shadow-xl hover:border-accent/30 hover:-translate-y-1 transition-all duration-200 flex flex-col justify-between">
      <div>
        {/* Header row */}
        <div className="flex justify-between items-start mb-4">
          <div className={`${companyColor(company)} w-12 h-12 flex items-center justify-center rounded-xl shrink-0 shadow-sm`}>
            <span className="text-white font-bold text-sm tracking-wide">{initials}</span>
          </div>

          <div className="flex items-center gap-2">
            {/* Clickable score ring with popup */}
            <div ref={scoreRef} className="relative">
              <button
                type="button"
                onClick={() => setShowScorePopup((v) => !v)}
                title="View score breakdown"
                className={`relative flex items-center justify-center w-10 h-10 ${scoreColor} cursor-pointer hover:scale-110 transition-transform`}
                aria-label="Match score breakdown"
              >
                <svg className="w-10 h-10 transform -rotate-90" viewBox="0 0 36 36">
                  <path className="text-gray-200 dark:text-gray-700" strokeWidth="3" stroke="currentColor" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
                  <path
                    className="stroke-current transition-all duration-1000 ease-out"
                    strokeWidth="3"
                    strokeDasharray={`${matchScore}, 100`}
                    strokeLinecap="round"
                    fill="none"
                    d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                  />
                </svg>
                <span className="absolute text-[10px] font-bold text-gray-700 dark:text-gray-300">{matchScore}%</span>
              </button>

              <AnimatePresence>
                {showScorePopup && (
                  <ScorePopup matchScore={matchScore} onClose={() => setShowScorePopup(false)} />
                )}
              </AnimatePresence>
            </div>

            {/* Bookmark button with sync indicator */}
            <div className="relative flex items-center gap-1">
              <AnimatePresence>
                {bookmarkLabel && (
                  <motion.span
                    key={bookmarkLabel}
                    initial={{ opacity: 0, x: -4 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -4 }}
                    transition={{ duration: 0.2 }}
                    className={`text-[10px] font-bold absolute right-full mr-1.5 whitespace-nowrap ${bookmarkLabel === "Saved" ? "text-accent" : "text-gray-400"}`}
                  >
                    {bookmarkLabel}
                  </motion.span>
                )}
              </AnimatePresence>
              <button
                onClick={handleBookmark}
                disabled={bookmarkLoading}
                title={bookmarked ? "Remove bookmark" : "Save job"}
                className="p-1.5 rounded-lg transition-colors hover:bg-gray-100 dark:hover:bg-gray-700 disabled:opacity-60"
              >
                {bookmarkLoading ? (
                  <Loader2 className="w-4 h-4 text-gray-400 animate-spin" />
                ) : (
                  <Bookmark className={`w-4 h-4 transition-colors ${bookmarked ? "fill-accent text-accent" : "text-gray-400 hover:text-accent"}`} />
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Matched / missing skills */}
        {matchedSkills && matchedSkills.length > 0 && (
          <p className="text-xs text-green-600 dark:text-green-400 font-semibold mb-1 -mt-1">
            ✔ Matched: {matchedSkills.length > 4 ? `${matchedSkills.slice(0, 4).join(", ")} +${matchedSkills.length - 4} more` : matchedSkills.join(", ")}
          </p>
        )}
        {missingSkills && missingSkills.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-3">
            <span className="text-xs text-red-500 font-semibold mr-1">❌ Missing:</span>
            {missingSkills.slice(0, 4).map((skill, i) => (
              <span key={i} className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-[2px] bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded-md border border-red-200 dark:border-red-800/50">
                {skill}
              </span>
            ))}
            {missingSkills.length > 4 && (
              <span className="text-[10px] font-bold text-red-400 px-1 py-[2px]">+{missingSkills.length - 4} more</span>
            )}
          </div>
        )}

        {/* Why this job? */}
        {matchedSkills && matchedSkills.length > 0 && (
          <div className="bg-indigo-50/50 dark:bg-indigo-900/10 border border-indigo-100 dark:border-indigo-800/30 p-3 rounded-xl mb-4">
            <p className="text-xs text-indigo-700 dark:text-indigo-400 font-medium leading-relaxed">
              <span className="font-bold mr-1">💡 Why this job?</span>
              This role aligns with your expertise in <strong>{matchedSkills.slice(0, 2).join(" and ")}</strong>.
            </p>
          </div>
        )}

        <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-1 group-hover:text-accent transition-colors">
          {title}
        </h3>
        <p className="text-gray-600 dark:text-gray-400 font-medium mb-1">{company}</p>

        {/* Star rating + reviews — loads async from backend */}
        {reviewLoading ? (
          <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded animate-pulse mb-3 w-36" />
        ) : companyData ? (
          <>
            <div className="flex items-center gap-2 mb-0.5">
              <StarRating rating={companyData.rating} />
              <span className="text-sm font-bold text-amber-500">{companyData.rating.toFixed(1)}</span>
              <span className="text-xs text-gray-400 dark:text-gray-500">({companyData.reviewCount.toLocaleString()} reviews)</span>
            </div>

            {/* Review snippet */}
            <p className="text-xs text-gray-400 dark:text-gray-500 italic mb-3 leading-relaxed">
              &ldquo;{companyData.reviews[0].text}&rdquo;
              {companyData.reviews[1] && <> &middot; &ldquo;{companyData.reviews[1].text}&rdquo;</>}
            </p>

            <button
              onClick={() => setShowReviews((v) => !v)}
              className="flex items-center gap-1 text-xs font-semibold text-accent hover:text-accent-hover mb-3 transition-colors"
            >
              {showReviews ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              {showReviews ? "Hide reviews" : "See reviews"}
            </button>

            {showReviews && (
              <div className="mb-4 space-y-2 bg-gray-50 dark:bg-gray-700/50 rounded-xl p-3">
                {companyData.reviews.map((r, i) => (
                  <div key={i} className="flex items-start gap-2">
                    <div className="shrink-0 mt-0.5"><StarRating rating={r.rating} size="xs" /></div>
                    <div>
                      <span className="text-xs font-semibold text-gray-600 dark:text-gray-400">{r.author}: </span>
                      <span className="text-xs text-gray-500 dark:text-gray-400 italic">&ldquo;{r.text}&rdquo;</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        ) : null}

        {source && (
          <div className={`mb-3 inline-flex w-fit items-center rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide ${
            source === "LinkedIn"
              ? "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400"
              : source === "Indeed"
              ? "bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400"
              : source === "Internshala"
              ? "bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400"
              : "bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400"
          }`}>
            {source}
          </div>
        )}

        {/* Location */}
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400 text-sm bg-gray-50 dark:bg-gray-700 px-3 py-2 rounded-lg">
            <MapPin className="w-4 h-4 shrink-0" />
            <span>{location}</span>
          </div>
        </div>


        {description && (
          <p className="mb-4 text-sm leading-6 text-gray-500 dark:text-gray-400">
            {description.length > 120 ? `${description.slice(0, 120)}…` : description}
          </p>
        )}
      </div>

      <div className="flex gap-2">
        {onTrack && (
          <button
            onClick={() => onTrack({ id, title, company, location, matchScore })}
            className="flex-1 flex items-center justify-center gap-1.5 bg-accent/10 hover:bg-accent/20 text-accent font-semibold py-3 rounded-xl transition-all text-sm"
          >
            + Track
          </button>
        )}
        <button
          type="button"
          onClick={() => applyUrl && window.open(applyUrl, "_blank", "noopener,noreferrer")}
          disabled={!applyUrl}
          className={`${onTrack ? "flex-1" : "w-full"} flex items-center justify-center gap-2 bg-gray-50 dark:bg-gray-700 hover:bg-accent hover:text-white text-gray-700 dark:text-gray-300 font-semibold py-3 rounded-xl transition-all active:scale-95 group-hover:shadow-md disabled:opacity-40 disabled:cursor-not-allowed`}
        >
          Apply Now
          <ExternalLink className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
});

/* ── Skeleton ──────────────────────────────────────────────────────────────── */

export const JobCardSkeleton = memo(function JobCardSkeleton() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 border border-gray-100 dark:border-gray-700 shadow-sm animate-pulse">
      <div className="flex justify-between mb-4">
        <div className="w-12 h-12 rounded-xl bg-gray-200 dark:bg-gray-700" />
        <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-gray-700" />
      </div>
      <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-3" />
      <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-full mb-2" />
      <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/2 mb-4" />
      <div className="flex gap-1 mb-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-3 w-12 bg-gray-200 dark:bg-gray-700 rounded-full" />
        ))}
      </div>
      <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-full mb-2" />
      <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-5/6 mb-6" />
      <div className="h-11 bg-gray-200 dark:bg-gray-700 rounded-xl" />
    </div>
  );
});
