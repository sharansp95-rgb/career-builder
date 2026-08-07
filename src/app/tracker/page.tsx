"use client";

import { useEffect, useState, useCallback } from "react";
import AuthGuard from "@/components/AuthGuard";
import { motion } from "framer-motion";
import {
  Kanban, X, Bookmark, Briefcase, MessageSquare, Trophy, ArrowRight,
} from "lucide-react";
import Link from "next/link";
import { COLUMNS, type TrackerBoard, type TrackerColumn, type TrackerJob } from "@/lib/tracker";
import api from "@/lib/api";
import { toast } from "@/components/Toast";

// ── Column styles ──────────────────────────────────────────────────────────────

const COLUMN_STYLES: Record<TrackerColumn, { border: string; bg: string; icon: React.ReactNode }> = {
  "Saved": {
    border: "border-blue-200 dark:border-blue-800",
    bg: "bg-blue-50 dark:bg-blue-900/20",
    icon: <Bookmark className="w-4 h-4 text-blue-500" />,
  },
  "Applied": {
    border: "border-amber-200 dark:border-amber-800",
    bg: "bg-amber-50 dark:bg-amber-900/20",
    icon: <Briefcase className="w-4 h-4 text-amber-500" />,
  },
  "Interview": {
    border: "border-violet-200 dark:border-violet-800",
    bg: "bg-violet-50 dark:bg-violet-900/20",
    icon: <MessageSquare className="w-4 h-4 text-violet-500" />,
  },
  "Offer/Rejected": {
    border: "border-green-200 dark:border-green-800",
    bg: "bg-green-50 dark:bg-green-900/20",
    icon: <Trophy className="w-4 h-4 text-green-500" />,
  },
};

const MOVE_BTN_STYLES: Record<TrackerColumn, string> = {
  "Saved":          "text-blue-600 dark:text-blue-400 border-blue-200 dark:border-blue-700 hover:bg-blue-50 dark:hover:bg-blue-900/30",
  "Applied":        "text-amber-600 dark:text-amber-400 border-amber-200 dark:border-amber-700 hover:bg-amber-50 dark:hover:bg-amber-900/30",
  "Interview":      "text-violet-600 dark:text-violet-400 border-violet-200 dark:border-violet-700 hover:bg-violet-50 dark:hover:bg-violet-900/30",
  "Offer/Rejected": "text-green-600 dark:text-green-400 border-green-200 dark:border-green-700 hover:bg-green-50 dark:hover:bg-green-900/30",
};

// ── Skeleton card ──────────────────────────────────────────────────────────────

function KanbanCardSkeleton() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-100 dark:border-gray-700 p-2 animate-pulse min-h-[60px] flex items-center gap-2">
      <div className="w-5 h-5 rounded bg-gray-200 dark:bg-gray-700 shrink-0 ml-2" />
      <div className="flex-1 space-y-1.5 pr-2">
        <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-3/4" />
        <div className="h-2.5 bg-gray-200 dark:bg-gray-700 rounded w-1/2" />
      </div>
    </div>
  );
}

// ── Card ───────────────────────────────────────────────────────────────────────

function JobChip({
  job,
  onRemove,
  onMove,
}: {
  job: TrackerJob;
  onRemove: (id: number) => void;
  onMove: (id: number, toCol: TrackerColumn) => void;
}) {
  const scoreColor =
    job.matchScore >= 70 ? "text-green-600" : job.matchScore >= 40 ? "text-orange-500" : "text-red-500";
  const otherCols = COLUMNS.filter((c) => c !== job.column);

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-100 dark:border-gray-700 p-2 shadow-sm flex flex-col gap-2 group">
      <div className="flex items-center gap-2 min-h-[44px]">
        <div className="flex-1 min-w-0 pl-1">
          <p className="font-semibold text-sm text-gray-900 dark:text-white truncate">{job.title}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400 truncate">{job.company}</p>
          <div className="flex items-center gap-2 mt-0.5">
            <span className={`text-[11px] font-bold ${scoreColor}`}>{job.matchScore}% match</span>
            {job.location && <span className="text-[11px] text-gray-400 truncate">{job.location}</span>}
          </div>
        </div>
        <button
          onClick={() => onRemove(job.id)}
          className="min-w-[36px] min-h-[44px] flex items-center justify-center rounded-lg opacity-100 md:opacity-0 group-hover:opacity-100 hover:bg-red-50 dark:hover:bg-red-900/20 transition-all text-gray-400 hover:text-red-500 shrink-0"
          aria-label="Remove from tracker"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex items-center flex-wrap gap-1 pl-1 pb-0.5">
        <span className="text-[10px] text-gray-400 dark:text-gray-500 font-medium mr-0.5 shrink-0">Move →</span>
        {otherCols.map((col) => (
          <button
            key={col}
            onClick={() => onMove(job.id, col)}
            className={`text-[10px] font-semibold px-1.5 py-0.5 rounded-md border transition-colors ${MOVE_BTN_STYLES[col]}`}
          >
            {col === "Offer/Rejected" ? "Offer" : col}
          </button>
        ))}
      </div>
    </div>
  );
}

// ── Column ─────────────────────────────────────────────────────────────────────

function KanbanColumn({
  column,
  jobs,
  onRemove,
  onMove,
  loading,
}: {
  column: TrackerColumn;
  jobs: TrackerJob[];
  onRemove: (id: number) => void;
  onMove: (id: number, toCol: TrackerColumn) => void;
  loading: boolean;
}) {
  const { border, bg, icon } = COLUMN_STYLES[column];

  return (
    <div className={`flex flex-col rounded-2xl border ${border} ${bg} min-h-[200px] md:min-h-[300px] w-full flex-1`}>
      <div className="flex items-center gap-2 px-4 py-3 border-b border-inherit">
        {icon}
        <span className="font-bold text-sm text-gray-800 dark:text-white">{column}</span>
        <span className="ml-auto bg-white dark:bg-gray-700 text-gray-600 dark:text-gray-300 text-xs font-bold px-2 py-0.5 rounded-full shadow-sm">
          {loading ? "…" : jobs.length}
        </span>
      </div>

      <div className="flex-1 p-3 space-y-2 overflow-y-auto min-h-[80px]">
        {loading ? (
          <>
            <KanbanCardSkeleton />
            <KanbanCardSkeleton />
          </>
        ) : (
          jobs.map((job) => (
            <JobChip key={job.id} job={job} onRemove={onRemove} onMove={onMove} />
          ))
        )}
        {!loading && jobs.length === 0 && (
          <p className="text-xs text-gray-400 dark:text-gray-500 text-center py-8">No jobs here yet</p>
        )}
      </div>
    </div>
  );
}

// ── Page ───────────────────────────────────────────────────────────────────────

function TrackerContent() {
  const [board, setBoard] = useState<TrackerBoard>({
    Saved: [], Applied: [], Interview: [], "Offer/Rejected": [],
  });
  const [loading, setLoading] = useState(true);

  const fetchBoard = useCallback(async () => {
    try {
      const res = await api.get("/api/tracker");
      const data = res.data?.data || res.data;
      setBoard(data);
    } catch {
      // keep empty board on error
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void fetchBoard(); }, [fetchBoard]);

  const handleMove = useCallback((id: number, toCol: TrackerColumn) => {
    const fromCol = COLUMNS.find((col) => board[col].some((j) => j.id === id));
    if (!fromCol || fromCol === toCol) return;

    const job = board[fromCol].find((j) => j.id === id)!;

    setBoard((prev) => ({
      ...prev,
      [fromCol]: prev[fromCol].filter((j) => j.id !== id),
      [toCol]: [...prev[toCol], { ...job, column: toCol }],
    }));

    api.patch(`/api/tracker/${id}`, { column: toCol }).catch(() => {
      toast("Failed to move card — reverting", "error");
      void fetchBoard();
    });
  }, [board, fetchBoard]);

  const handleRemove = useCallback((id: number) => {
    setBoard((prev) => {
      const next = { ...prev };
      for (const col of COLUMNS) next[col] = prev[col].filter((j) => j.id !== id);
      return next;
    });
    void api.delete(`/api/tracker/${id}`).catch(() => void fetchBoard());
  }, [fetchBoard]);

  const totalJobs = COLUMNS.reduce((acc, col) => acc + board[col].length, 0);

  return (
    <div className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-8 sm:py-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-8 gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent/10 flex items-center justify-center">
            <Kanban className="w-5 h-5 text-accent" />
          </div>
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 dark:text-white">Application Tracker</h1>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              {loading
                ? "Loading…"
                : `${totalJobs} job${totalJobs !== 1 ? "s" : ""} tracked · Use Move → buttons to update status`}
            </p>
          </div>
        </div>
        <Link href="/jobs" className="btn-primary text-sm">
          + Add from Jobs
        </Link>
      </div>

      {!loading && totalJobs === 0 ? (
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center py-20 bg-white dark:bg-gray-800 rounded-3xl border border-dashed border-gray-200 dark:border-gray-700"
        >
          <div className="w-20 h-20 rounded-full bg-gray-50 dark:bg-gray-700 flex items-center justify-center mx-auto mb-6">
            <Kanban className="w-10 h-10 text-gray-300 dark:text-gray-500" />
          </div>
          <h2 className="text-xl font-bold text-gray-700 dark:text-gray-300 mb-2">No jobs tracked yet</h2>
          <p className="text-gray-500 dark:text-gray-400 mb-6 max-w-sm mx-auto text-sm leading-relaxed">
            Browse jobs and click <strong>Track</strong> to start managing your application pipeline here.
          </p>
          <Link href="/jobs" className="inline-flex items-center gap-2 btn-primary">
            Browse Jobs <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>
      ) : (
        <div className="flex flex-col gap-4 md:grid md:grid-cols-2 lg:grid-cols-4">
          {COLUMNS.map((col) => (
            <KanbanColumn
              key={col}
              column={col}
              jobs={board[col]}
              onRemove={handleRemove}
              onMove={handleMove}
              loading={loading}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function TrackerPage() {
  return (
    <AuthGuard requiredRole="job_seeker">
      <TrackerContent />
    </AuthGuard>
  );
}
