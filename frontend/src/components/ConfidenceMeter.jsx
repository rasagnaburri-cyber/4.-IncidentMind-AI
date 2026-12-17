import React from "react";
import { AlertTriangle, ShieldAlert } from "lucide-react";

export function ConfidenceMeter({ confidence, score, disclaimer }) {
  const pct = Math.round(((typeof score === "number" ? score : 0.6) || 0) * 100);
  const level = (confidence || "medium").toLowerCase();

  const barColor =
    level === "high"
      ? "bg-emerald-500"
      : level === "medium"
      ? "bg-amber-500"
      : "bg-rose-500";

  const textColor =
    level === "high"
      ? "text-emerald-600 dark:text-emerald-400"
      : level === "medium"
      ? "text-amber-600 dark:text-amber-400"
      : "text-rose-600 dark:text-rose-400";

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-indigo-500" />
          <span className="text-sm font-semibold">AI Confidence &amp; Uncertainty</span>
        </div>
        <span className={`text-sm font-bold uppercase ${textColor}`}>
          {level} ({pct}%)
        </span>
      </div>

      <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.min(100, Math.max(4, pct))}%` }}
        />
      </div>

      <div className="flex items-start gap-2 rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-xs text-amber-800 dark:text-amber-200">
        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-500" />
        <p>
          {disclaimer ||
            "Historical matches and AI hypotheses are advisory only. Never assume a previous fix is guaranteed without staging validation."}
        </p>
      </div>
    </div>
  );
}
