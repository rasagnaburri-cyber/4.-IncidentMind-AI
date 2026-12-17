import React from "react";
import {
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Database,
  PlusCircle,
  Sparkles,
} from "lucide-react";
import { IncidentStatsCharts } from "../components/IncidentStatsCharts";
import { SeverityBadge, StatusBadge } from "../components/SeverityBadge";

export function DashboardPage({
  incidents = [],
  health,
  memoryInsights,
  loading,
  error,
  onNavigate,
  onOpenIncident,
}) {
  const totalCount = incidents.length;
  const resolvedCount = incidents.filter((i) => i.status === "resolved").length;
  const criticalCount = incidents.filter((i) => i.severity === "critical").length;
  const totalMemories = memoryInsights?.total_memories ?? 0;

  return (
    <div className="space-y-6">
      {/* Hero / Quick Actions */}
      <div className="rounded-2xl border border-indigo-500/20 bg-gradient-to-br from-indigo-600/10 via-white to-slate-50 dark:from-indigo-500/15 dark:via-slate-900 dark:to-slate-950 p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
            <Sparkles className="w-3.5 h-3.5" />
            Persistent SRE Memory Agent
          </div>
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight">
            IncidentMind AI Command Center
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-300 max-w-2xl">
            Submit production incidents, recall matching historical root causes and runbooks from
            Hindsight persistent memory, analyze logs with Groq, and record verified outcomes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={() => onNavigate("submit")}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium shadow-sm transition"
          >
            <PlusCircle className="w-4 h-4" />
            Submit New Incident
          </button>
          <button
            type="button"
            onClick={() => onNavigate("memory")}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-100 dark:hover:bg-slate-800 text-sm font-medium transition"
          >
            <Brain className="w-4 h-4 text-indigo-500" />
            Inspect Hindsight Memory
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-500">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Total Stored Incidents</span>
            <Database className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold">{loading ? "..." : totalCount}</div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">
            Persisted in Hindsight documents
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Critical Severity</span>
            <AlertTriangle className="w-4 h-4 text-rose-500" />
          </div>
          <div className="text-2xl font-bold text-rose-500">{loading ? "..." : criticalCount}</div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">
            High-urgency production events
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Resolved with Feedback</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-emerald-500">
            {loading ? "..." : resolvedCount}
          </div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">
            Verified post-mortem knowledge
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Hindsight Memory Units</span>
            <Brain className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold">{loading ? "..." : totalMemories}</div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">
            {health?.hindsight_connected ? "Live Hindsight bank active" : "Hindsight offline"}
          </div>
        </div>
      </div>

      {/* Live Demo Guide */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold">Live Demonstration Scenario: Recurring DB Pool Timeout</h3>
          <button
            type="button"
            onClick={() => onNavigate("submit")}
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
          >
            Run Demo in Submit Page <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-3 space-y-1">
            <span className="font-semibold text-indigo-500">1. Submit First DB Timeout</span>
            <p className="text-slate-600 dark:text-slate-400">
              Load &ldquo;Demo Step 1&rdquo; on the Submit page. Groq analyzes the pool exhaustion and
              Hindsight persists the incident.
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-3 space-y-1">
            <span className="font-semibold text-emerald-500">2. Record Verified Resolution</span>
            <p className="text-slate-600 dark:text-slate-400">
              Mark the solution as worked with root cause &ldquo;Incorrect connection pool
              configuration&rdquo; and resolution &ldquo;Update pool settings &amp; restart&rdquo;.
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 p-3 space-y-1">
            <span className="font-semibold text-amber-500">3. Trigger Recurring Timeout</span>
            <p className="text-slate-600 dark:text-slate-400">
              Submit &ldquo;Demo Step 2&rdquo; (even after backend restart). Hindsight recalls Incident
              #1 and surfaces the previous root cause and fix.
            </p>
          </div>
        </div>
      </div>

      {/* Charts */}
      <IncidentStatsCharts incidents={incidents} />

      {/* Recent Incidents */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h3 className="text-sm font-semibold">Recent Incidents in Hindsight</h3>
          <button
            type="button"
            onClick={() => onNavigate("history")}
            className="text-xs font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
          >
            View All History
          </button>
        </div>
        {incidents.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500 dark:text-slate-400">
            No incidents submitted yet. Click &ldquo;Submit New Incident&rdquo; to begin.
          </div>
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {incidents.slice(0, 5).map((inc) => (
              <button
                key={inc.incident_id}
                type="button"
                onClick={() => onOpenIncident(inc.incident_id)}
                className="w-full px-5 py-3.5 text-left hover:bg-slate-50 dark:hover:bg-slate-800/50 flex flex-wrap items-center justify-between gap-3 transition"
              >
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-indigo-500">{inc.incident_id}</span>
                    <span className="text-xs font-mono text-slate-500 dark:text-slate-400">
                      {inc.service_name}
                    </span>
                  </div>
                  <div className="text-sm font-medium truncate">{inc.title}</div>
                </div>
                <div className="flex items-center gap-2">
                  <SeverityBadge severity={inc.severity} />
                  <StatusBadge status={inc.status} />
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
