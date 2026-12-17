import React from "react";
import {
  AlertCircle,
  Brain,
  CheckCircle2,
  Cpu,
  Database,
  FileCode2,
  PlusCircle,
} from "lucide-react";
import { ConfidenceMeter } from "../components/ConfidenceMeter";
import { FeedbackModal } from "../components/FeedbackModal";
import { RecommendationsPanel } from "../components/RecommendationsPanel";
import { OutcomeBadge, SeverityBadge, StatusBadge } from "../components/SeverityBadge";
import { SimilarIncidentsPanel } from "../components/SimilarIncidentsPanel";

export function AnalysisPage({
  analysisEnvelope,
  incidentDetail,
  onSelectIncident,
  onSubmitFeedback,
  onNavigate,
}) {
  const incident = incidentDetail || analysisEnvelope?.incident;
  const persistence = analysisEnvelope?.memory_persistence;
  const recallStatus = analysisEnvelope?.memory_recall_status;

  if (!incident) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-12 text-center space-y-3">
        <Brain className="w-10 h-10 text-indigo-500 mx-auto" />
        <h2 className="text-lg font-semibold">No Incident Selected for Analysis</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
          Submit a new incident or open a historical incident from Incident History to view AI root
          cause analysis, Hindsight recall matches, and recommended resolutions.
        </p>
        <button
          type="button"
          onClick={() => onNavigate("submit")}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium"
        >
          <PlusCircle className="w-4 h-4" />
          Submit Incident
        </button>
      </div>
    );
  }

  const ai = incident.ai_analysis;

  return (
    <div className="space-y-6">
      {/* Incident Header */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs font-bold px-2.5 py-1 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              {incident.incident_id}
            </span>
            <SeverityBadge severity={incident.severity} />
            <StatusBadge status={incident.status} />
            <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800">
              {incident.service_name}
            </span>
          </div>
          <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
            {incident.occurred_at}
          </span>
        </div>

        <h2 className="text-xl font-bold">{incident.title}</h2>
        <p className="text-sm text-slate-600 dark:text-slate-300">{incident.description}</p>

        {/* Persistence Confirmation Banner */}
        {persistence && (
          <div
            className={`rounded-lg p-3 text-xs flex items-start gap-2 border ${
              persistence.saved
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300"
                : "bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-400"
            }`}
          >
            {persistence.saved ? (
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            )}
            <div>
              {persistence.saved ? (
                <span>
                  <strong>Hindsight Memory Confirmed:</strong> Persisted to bank{" "}
                  <code className="font-mono">{persistence.bank_id}</code> (document{" "}
                  <code className="font-mono">{persistence.document_id}</code>).
                </span>
              ) : (
                <span>
                  <strong>Hindsight Persistence Failed:</strong> Memory was NOT saved (
                  {persistence.error || "Unknown error"}).
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* AI Analysis Summary & Findings */}
      {ai && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Cpu className="w-5 h-5 text-indigo-500" />
                <h3 className="text-base font-semibold">AI Incident Analysis</h3>
              </div>
              <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                Model: {ai.model_used}
              </span>
            </div>

            <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">{ai.summary}</p>

            {ai.historical_comparison && (
              <div className="rounded-lg bg-indigo-500/10 border border-indigo-500/20 p-3.5 text-xs space-y-1">
                <div className="font-semibold text-indigo-600 dark:text-indigo-300 flex items-center gap-1.5">
                  <Database className="w-3.5 h-3.5" />
                  Historical Comparison (Hindsight Context)
                </div>
                <p className="text-slate-700 dark:text-slate-200">{ai.historical_comparison}</p>
              </div>
            )}

            {ai.technical_findings?.length > 0 && (
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Extracted Technical Findings
                </h4>
                <ul className="space-y-1.5">
                  {ai.technical_findings.map((finding, idx) => (
                    <li
                      key={idx}
                      className="text-xs flex items-start gap-2 text-slate-700 dark:text-slate-200"
                    >
                      <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                      <span className="font-mono">{finding}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {ai.possible_root_causes?.length > 0 && (
              <div className="space-y-2 pt-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Possible Root Causes
                </h4>
                <div className="space-y-2.5">
                  {ai.possible_root_causes.map((rc, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3.5 space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold">{rc.cause}</span>
                        <span className="text-[11px] uppercase font-semibold px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-300">
                          {rc.likelihood} likelihood
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-300">
                        <strong>Evidence:</strong> {rc.evidence}
                      </p>
                      {rc.uncertainty_note && (
                        <p className="text-xs text-amber-600 dark:text-amber-400">
                          <strong>Needs verification:</strong> {rc.uncertainty_note}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <ConfidenceMeter
              confidence={ai.confidence}
              score={ai.confidence_score}
              disclaimer={ai.uncertainty_disclaimer}
            />

            {(incident.verified_root_cause || incident.verified_resolution) && (
              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-2 text-xs">
                <div className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  Verified Post-Mortem Outcome
                </div>
                {incident.verified_root_cause && (
                  <p>
                    <strong>Root Cause:</strong> {incident.verified_root_cause}
                  </p>
                )}
                {incident.verified_resolution && (
                  <p>
                    <strong>Resolution:</strong> {incident.verified_resolution}
                  </p>
                )}
              </div>
            )}

            {(incident.error_logs || incident.stack_trace) && (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <FileCode2 className="w-4 h-4 text-slate-400" />
                  Submitted Telemetry
                </div>
                {incident.error_logs && (
                  <details open className="text-xs">
                    <summary className="cursor-pointer font-medium text-slate-500">
                      Error Logs
                    </summary>
                    <pre className="mt-1.5 p-2.5 rounded bg-slate-950 text-slate-200 font-mono text-[11px] overflow-x-auto max-h-40">
                      {incident.error_logs}
                    </pre>
                  </details>
                )}
                {incident.stack_trace && (
                  <details className="text-xs">
                    <summary className="cursor-pointer font-medium text-slate-500">
                      Stack Trace
                    </summary>
                    <pre className="mt-1.5 p-2.5 rounded bg-slate-950 text-slate-200 font-mono text-[11px] overflow-x-auto max-h-40">
                      {incident.stack_trace}
                    </pre>
                  </details>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Similar Historical Incidents */}
      <SimilarIncidentsPanel
        matches={incident.similar_incidents || []}
        recallStatus={recallStatus}
        onSelectIncident={onSelectIncident}
      />

      {/* Recommended Solutions */}
      {ai && (
        <RecommendationsPanel
          steps={ai.recommended_solutions || []}
          safetyNotice={ai.safety_notice}
        />
      )}

      {/* Previous Feedback History */}
      {incident.feedback_history?.length > 0 && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-semibold">Recorded Developer Feedback</h3>
          <div className="space-y-2">
            {incident.feedback_history.map((fb) => (
              <div
                key={fb.feedback_id}
                className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <OutcomeBadge outcome={fb.worked} />
                    <span className="font-mono text-slate-500">{fb.resolved_by}</span>
                  </div>
                  <span className="font-mono text-slate-400">{fb.submitted_at}</span>
                </div>
                <p>
                  <strong>Actual Root Cause:</strong> {fb.actual_root_cause}
                </p>
                <p>
                  <strong>Resolution:</strong> {fb.resolution_steps}
                </p>
                {fb.post_mortem_notes && (
                  <p className="text-slate-500 dark:text-slate-400">{fb.post_mortem_notes}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Continuous Learning Feedback Form */}
      <FeedbackModal incident={incident} onSubmit={onSubmitFeedback} />
    </div>
  );
}
