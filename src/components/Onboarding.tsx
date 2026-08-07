"use client";

import { useState, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowRight } from "lucide-react";

const STEPS = [
  {
    href: "/upload",
    title: "Start here: Upload your resume",
    body: "Upload your resume to get AI-powered job recommendations tailored to your skills.",
  },
  {
    href: "/jobs",
    title: "View your AI-matched jobs",
    body: "Browse personalized job matches ranked by how well they fit your resume.",
  },
  {
    href: "/tracker",
    title: "Track your applications here",
    body: "Keep track of every job you apply to using your personal Kanban board.",
  },
];

const LS_KEY = "careerbuilder_onboarded";
const TOOLTIP_W = 300;

export function Onboarding() {
  const [step, setStep] = useState(0);
  const [visible, setVisible] = useState(false);
  const [rect, setRect] = useState<DOMRect | null>(null);

  const updateRect = useCallback(() => {
    const el = document.querySelector<HTMLAnchorElement>(`a[href="${STEPS[step].href}"]`);
    if (el) setRect(el.getBoundingClientRect());
  }, [step]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (localStorage.getItem(LS_KEY)) return;
    const t = setTimeout(() => setVisible(true), 900);
    return () => clearTimeout(t);
  }, []);

  useEffect(() => {
    if (!visible) return;
    updateRect();
    window.addEventListener("resize", updateRect);
    return () => window.removeEventListener("resize", updateRect);
  }, [visible, updateRect]);

  const dismiss = useCallback(() => {
    setVisible(false);
    localStorage.setItem(LS_KEY, "1");
  }, []);

  const next = () => {
    if (step < STEPS.length - 1) setStep((s) => s + 1);
    else dismiss();
  };

  if (!visible) return null;

  const tipTop = rect ? rect.bottom + 14 : 80;
  const tipLeft = rect
    ? Math.min(
        Math.max(rect.left + rect.width / 2 - TOOLTIP_W / 2, 12),
        window.innerWidth - TOOLTIP_W - 12,
      )
    : 12;

  return (
    <AnimatePresence>
      {visible && (
        <>
          {/* Backdrop */}
          <motion.div
            key="backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={dismiss}
            className="fixed inset-0 z-[9990] bg-black/40"
          />

          {/* Highlight ring around nav target */}
          {rect && (
            <motion.div
              key={`ring-${step}`}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              transition={{ type: "spring", stiffness: 400, damping: 28 }}
              style={{
                position: "fixed",
                top: rect.top - 8,
                left: rect.left - 12,
                width: rect.width + 24,
                height: rect.height + 16,
                zIndex: 9995,
                borderRadius: 12,
                boxShadow: "0 0 0 3px #3b82f6, 0 0 16px 2px rgba(59,130,246,0.4)",
                pointerEvents: "none",
              }}
            />
          )}

          {/* Tooltip card */}
          <motion.div
            key={`tip-${step}`}
            initial={{ opacity: 0, y: -8, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.95 }}
            transition={{ type: "spring", stiffness: 380, damping: 30 }}
            style={{ position: "fixed", top: tipTop, left: tipLeft, width: TOOLTIP_W, zIndex: 9999 }}
            className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-gray-100 dark:border-gray-700 p-5"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Step indicator dots */}
            <div className="flex items-center gap-1.5 mb-3">
              {STEPS.map((_, i) => (
                <div
                  key={i}
                  className={`h-1.5 rounded-full transition-all duration-300 ${
                    i === step ? "w-6 bg-blue-500" : "w-2 bg-gray-200 dark:bg-gray-600"
                  }`}
                />
              ))}
              <span className="ml-auto text-[10px] font-bold text-gray-400 tabular-nums">
                {step + 1} / {STEPS.length}
              </span>
            </div>

            <h3 className="text-sm font-bold text-gray-900 dark:text-white mb-1.5">
              {STEPS[step].title}
            </h3>
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-4 leading-relaxed">
              {STEPS[step].body}
            </p>

            <div className="flex items-center gap-2">
              <button
                onClick={next}
                className="flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-xl transition-colors"
              >
                {step < STEPS.length - 1 ? (
                  <><ArrowRight className="w-3.5 h-3.5" /> Next</>
                ) : (
                  "Finish"
                )}
              </button>
              <button
                onClick={dismiss}
                className="px-3 py-2 text-xs font-medium text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 transition-colors"
              >
                Skip tour
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
