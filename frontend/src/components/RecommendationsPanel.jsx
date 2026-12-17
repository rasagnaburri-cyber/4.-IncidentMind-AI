import React from "react";
import { CheckSquare, ShieldCheck, Wrench } from "lucide-react";

export function RecommendationsPanel({ steps = [], safetyNotice }) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Wrench className="w-5 h-5 text-emerald-500" />
          <h3 className="text-base font-semibold">Recommended Troubleshooting &amp; Remediation Steps</h3>
        </div>
        <span className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
          Human-Verified Only
        </span>
      </div>

      {steps.length === 0 ? (
        <p className="text-sm text-slate-500 dark:text-slate-400">
          No remediation steps were returned for this incident.
        </p>
      ) : (
        <div className="space-y-3">
          {steps.map((step, idx) => (
            <div
              key={`${step.step_number}-${idx}`}
              className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="w-6 h-6 rounded-full bg-indigo-600 text-white text-xs font-bold flex items-center justify-center shrink-0">
                    {step.step_number || idx + 1}
                  </span>
                  <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {step.action}
                  </h4>
                </div>
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  {step.risk_level || "manual_verification"}
                </span>
              </div>

              {step.rationale && (
                <p className="text-xs text-slate-600 dark:text-slate-300 pl-8">{step.rationale}</p>
              )}

              {step.validation_check && (
                <div className="ml-8 rounded-md bg-indigo-500/5 border border-indigo-500/20 px-3 py-2 text-xs flex items-start gap-2">
                  <CheckSquare className="w-3.5 h-3.5 text-indigo-500 shrink-0 mt-0.5" />
                  <div>
                    <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                      Validation check:{" "}
                    </span>
                    <span className="text-slate-700 dark:text-slate-200">{step.validation_check}</span>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <p className="text-xs text-slate-500 dark:text-slate-400 border-t border-slate-200 dark:border-slate-800 pt-3">
        {safetyNotice ||
          "Recommendations require engineering validation. Never execute automated production fixes without verification."}
      </p>
    </div>
  );
}
