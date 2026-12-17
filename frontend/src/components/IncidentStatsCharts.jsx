import React from "react";

export function IncidentStatsCharts({ incidents = [] }) {
  const severityCounts = { critical: 0, high: 0, medium: 0, low: 0 };
  const serviceCounts = {};
  let resolvedCount = 0;
  let verifiedWorkedCount = 0;

  for (const inc of incidents) {
    const sev = (inc.severity || "medium").toLowerCase();
    if (sev in severityCounts) severityCounts[sev] += 1;
    const svc = inc.service_name || "unknown";
    serviceCounts[svc] = (serviceCounts[svc] || 0) + 1;
    if (inc.status === "resolved") resolvedCount += 1;
    if (inc.verified_worked === true) verifiedWorkedCount += 1;
  }

  const total = incidents.length || 1;
  const topServices = Object.entries(serviceCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);

  const severityRows = [
    { label: "Critical", count: severityCounts.critical, color: "bg-rose-500" },
    { label: "High", count: severityCounts.high, color: "bg-amber-500" },
    { label: "Medium", count: severityCounts.medium, color: "bg-sky-500" },
    { label: "Low", count: severityCounts.low, color: "bg-slate-400" },
  ];

  const resolvedPct = incidents.length ? Math.round((resolvedCount / incidents.length) * 100) : 0;
  const circumference = 2 * Math.PI * 36;
  const strokeDashoffset = circumference - (resolvedPct / 100) * circumference;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200 mb-4">
          Severity Distribution
        </h3>
        <div className="space-y-3">
          {severityRows.map((row) => {
            const pct = incidents.length ? Math.round((row.count / total) * 100) : 0;
            return (
              <div key={row.label} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-600 dark:text-slate-300 font-medium">{row.label}</span>
                  <span className="text-slate-500 dark:text-slate-400 font-mono">
                    {row.count} ({pct}%)
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${row.color} transition-all duration-500`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200 mb-4">
          Incidents by Service
        </h3>
        {topServices.length === 0 ? (
          <p className="text-xs text-slate-500 dark:text-slate-400 py-8 text-center">
            No incidents recorded in Hindsight yet.
          </p>
        ) : (
          <div className="space-y-3">
            {topServices.map(([service, count]) => {
              const pct = Math.round((count / total) * 100);
              return (
                <div key={service} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-mono text-slate-700 dark:text-slate-200 truncate max-w-[180px]">
                      {service}
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 font-mono">{count}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-indigo-500 transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 flex flex-col justify-between">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200">
          Resolution &amp; Learning Rate
        </h3>
        <div className="flex items-center gap-5 my-3">
          <div className="relative w-24 h-24 shrink-0">
            <svg className="w-24 h-24 -rotate-90" viewBox="0 0 88 88">
              <circle
                cx="44"
                cy="44"
                r="36"
                fill="none"
                strokeWidth="8"
                className="stroke-slate-100 dark:stroke-slate-800"
              />
              <circle
                cx="44"
                cy="44"
                r="36"
                fill="none"
                strokeWidth="8"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                className="stroke-emerald-500 transition-all duration-700"
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-lg font-bold">{resolvedPct}%</span>
            </div>
          </div>
          <div className="space-y-1.5 text-xs">
            <div className="flex items-center justify-between gap-4">
              <span className="text-slate-500 dark:text-slate-400">Resolved</span>
              <span className="font-semibold text-emerald-500">{resolvedCount}</span>
            </div>
            <div className="flex items-center justify-between gap-4">
              <span className="text-slate-500 dark:text-slate-400">Verified Fix</span>
              <span className="font-semibold text-indigo-400">{verifiedWorkedCount}</span>
            </div>
            <div className="flex items-center justify-between gap-4">
              <span className="text-slate-500 dark:text-slate-400">Active / Open</span>
              <span className="font-semibold text-amber-500">
                {Math.max(0, incidents.length - resolvedCount)}
              </span>
            </div>
          </div>
        </div>
        <p className="text-[11px] text-slate-500 dark:text-slate-400">
          Verified outcomes are stored in Hindsight to guide future incident recommendations.
        </p>
      </div>
    </div>
  );
}
