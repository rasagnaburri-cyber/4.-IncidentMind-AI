import React from "react";
import { ArrowUpRight, Brain, CheckCircle2, History } from "lucide-react";
import { OutcomeBadge, SeverityBadge } from "./SeverityBadge";

export function SimilarIncidentsPanel({
  matches = [],
  recallStatus,
  onSelectIncident,
}) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <History className="w-5 h-5 text-indigo-500" />
          <h3 className="text-base font-semibold">Similar Historical Incidents (Hindsight Recall)</h3>
        </div>
        <span className="text-xs px-2.5 py-1 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20 font-medium">
          {matches.length} {matches.length === 1 ? "match" : "matches"} • {recallStatus || "recalled"}
        </span>
      </div>

      {matches.length === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 dark:border-slate-700 p-6 text-center space-y-2">
          <Brain className="w-8 h-8 text-slate-400 mx-auto" />
          <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
            No matching historical incidents found in Hindsight yet
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            This incident has been retained in Hindsight persistent memory. Submit resolution feedback
            once resolved so future similar incidents retrieve this runbook automatically.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {matches.map((match, idx) => {
            const scorePct =
              match.similarity_score != null ? Math.round(match.similarity_score * 100) : null;
            return (
              <div
                key={`${match.memory_id}-${idx}`}
                className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      {match.incident_id && (
                        <span className="text-xs font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                          {match.incident_id}
                        </span>
                      )}
                      {match.severity && <SeverityBadge severity={match.severity} />}
                      <OutcomeBadge outcome={match.verified_outcome} />
                      {match.memory_type && (
                        <span className="text-[11px] px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-mono">
                          {match.memory_type}
                        </span>
                      )}
                    </div>
                    <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {match.title || "Recalled Historical Memory"}
                    </h4>
                  </div>

                  <div className="flex items-center gap-2">
                    {scorePct !== null && (
                      <span className="text-xs font-mono px-2.5 py-1 rounded-md bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                        Relevance: {scorePct}%
                      </span>
                    )}
                    {match.incident_id && onSelectIncident && (
                      <button
                        type="button"
                        onClick={() => onSelectIncident(match.incident_id)}
                        className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
                      >
                        Open <ArrowUpRight className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>

                {match.previous_root_cause && (
                  <div className="text-xs space-y-0.5">
                    <span className="font-semibold text-slate-700 dark:text-slate-300">
                      Previous Root Cause:{" "}
                    </span>
                    <span className="text-slate-600 dark:text-slate-300">
                      {match.previous_root_cause}
                    </span>
                  </div>
                )}

                {match.previous_resolution && (
                  <div className="rounded-md bg-emerald-500/5 border border-emerald-500/20 p-2.5 text-xs flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-semibold text-emerald-700 dark:text-emerald-300">
                        Previous Resolution:{" "}
                      </span>
                      <span className="text-slate-700 dark:text-slate-200">
                        {match.previous_resolution}
                      </span>
                    </div>
                  </div>
                )}

                <details className="text-xs text-slate-500 dark:text-slate-400">
                  <summary className="cursor-pointer hover:text-slate-700 dark:hover:text-slate-200 font-medium">
                    View recalled Hindsight memory fact
                  </summary>
                  <p className="mt-2 whitespace-pre-wrap font-mono text-[11px] bg-white dark:bg-slate-900 p-2.5 rounded border border-slate-200 dark:border-slate-800">
                    {match.memory_text}
                  </p>
                </details>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
