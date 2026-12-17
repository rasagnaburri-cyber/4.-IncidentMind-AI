import React from "react";

const SEVERITY_STYLES = {
  critical: "bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30",
  high: "bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30",
  medium: "bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30",
  low: "bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/30",
};

const STATUS_STYLES = {
  open: "bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30",
  investigating: "bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30",
  mitigated: "bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 border-indigo-500/30",
  resolved: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30",
};

export function SeverityBadge({ severity }) {
  const key = (severity || "medium").toLowerCase();
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wide border ${
        SEVERITY_STYLES[key] || SEVERITY_STYLES.medium
      }`}
    >
      <span
        className={`w-1.5 h-1.5 rounded-full ${
          key === "critical"
            ? "bg-rose-500 animate-pulse"
            : key === "high"
            ? "bg-amber-500"
            : key === "medium"
            ? "bg-sky-500"
            : "bg-slate-400"
        }`}
      />
      {key}
    </span>
  );
}

export function StatusBadge({ status }) {
  const key = (status || "open").toLowerCase();
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize border ${
        STATUS_STYLES[key] || STATUS_STYLES.open
      }`}
    >
      {key}
    </span>
  );
}

export function OutcomeBadge({ outcome }) {
  if (outcome === true || outcome === "worked") {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
        Verified Worked
      </span>
    );
  }
  if (outcome === false || outcome === "failed") {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30">
        Did Not Work
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-slate-500/10 text-slate-500 dark:text-slate-400 border border-slate-500/20">
      Pending Verification
    </span>
  );
}
