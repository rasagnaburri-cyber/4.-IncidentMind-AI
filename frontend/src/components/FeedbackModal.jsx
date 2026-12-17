import React, { useState } from "react";
import { CheckCircle2, Loader2, ThumbsDown, ThumbsUp } from "lucide-react";

export function FeedbackModal({ incident, onSubmit, defaultDemoFeedback = null }) {
  const [worked, setWorked] = useState(
    defaultDemoFeedback?.worked !== undefined ? defaultDemoFeedback.worked : true
  );
  const [actualRootCause, setActualRootCause] = useState(
    defaultDemoFeedback?.actual_root_cause ||
      incident?.verified_root_cause ||
      incident?.ai_analysis?.possible_root_causes?.[0]?.cause ||
      ""
  );
  const [resolutionSteps, setResolutionSteps] = useState(
    defaultDemoFeedback?.resolution_steps ||
      incident?.verified_resolution ||
      incident?.ai_analysis?.recommended_solutions?.[0]?.action ||
      ""
  );
  const [postMortemNotes, setPostMortemNotes] = useState(
    defaultDemoFeedback?.post_mortem_notes || ""
  );
  const [resolvedBy, setResolvedBy] = useState(defaultDemoFeedback?.resolved_by || "sre-oncall");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  const handleLoadDemoFeedback = () => {
    setWorked(true);
    setActualRootCause(
      "Incorrect connection pool configuration: max_pool_size was left at default 5 with a 1500ms acquire timeout, causing connection starvation under concurrent checkout requests."
    );
    setResolutionSteps(
      "Updated DB_POOL_MAX_SIZE from 5 to 30 and DB_POOL_ACQUIRE_TIMEOUT_MS from 1500 to 5000, validated connection count against RDS max_connections in staging, and restarted checkout-service."
    );
    setPostMortemNotes(
      "Verified p99 checkout latency recovered below 180ms and pool wait queue cleared to 0."
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const resp = await onSubmit(incident.incident_id, {
        worked,
        actual_root_cause: actualRootCause,
        resolution_steps: resolutionSteps,
        post_mortem_notes: postMortemNotes,
        resolved_by: resolvedBy,
      });
      const fbSaved = resp?.feedback_memory_persistence?.saved;
      const incSaved = resp?.incident_memory_persistence?.saved;
      if (fbSaved && incSaved) {
        setSuccessMsg(
          `Verified outcome persisted to Hindsight bank '${resp.feedback_memory_persistence.bank_id}'. Future similar incidents will recall this learning.`
        );
      } else {
        setError(
          resp?.feedback_memory_persistence?.error ||
            resp?.incident_memory_persistence?.error ||
            "Feedback processed, but Hindsight did not confirm persistence."
        );
      }
    } catch (err) {
      setError(err.message || "Failed to submit feedback");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold">Continuous Learning — Resolution Feedback</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Mark whether the suggested solution worked to teach Hindsight for future incidents.
          </p>
        </div>
        <button
          type="button"
          onClick={handleLoadDemoFeedback}
          className="text-xs px-3 py-1.5 rounded-lg border border-indigo-500/30 bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 hover:bg-indigo-500/20 font-medium"
        >
          Fill Demo DB Pool Resolution
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => setWorked(true)}
          className={`flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg border text-sm font-medium transition ${
            worked
              ? "bg-emerald-500/15 border-emerald-500 text-emerald-600 dark:text-emerald-300"
              : "border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          }`}
        >
          <ThumbsUp className="w-4 h-4" />
          Solution Worked
        </button>
        <button
          type="button"
          onClick={() => setWorked(false)}
          className={`flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg border text-sm font-medium transition ${
            !worked
              ? "bg-rose-500/15 border-rose-500 text-rose-600 dark:text-rose-300"
              : "border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          }`}
        >
          <ThumbsDown className="w-4 h-4" />
          Did Not Work
        </button>
      </div>

      <div className="space-y-3">
        <div>
          <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
            Confirmed / Actual Root Cause *
          </label>
          <input
            type="text"
            required
            minLength={3}
            value={actualRootCause}
            onChange={(e) => setActualRootCause(e.target.value)}
            placeholder="e.g., Incorrect connection pool configuration (max_pool_size=5)"
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
            Resolution Steps Taken *
          </label>
          <textarea
            rows={3}
            required
            minLength={3}
            value={resolutionSteps}
            onChange={(e) => setResolutionSteps(e.target.value)}
            placeholder="Describe what changes were validated and applied..."
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Post-Mortem Notes
            </label>
            <input
              type="text"
              value={postMortemNotes}
              onChange={(e) => setPostMortemNotes(e.target.value)}
              placeholder="Latency metrics, follow-up alerts..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Engineer / Responder
            </label>
            <input
              type="text"
              required
              value={resolvedBy}
              onChange={(e) => setResolvedBy(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-rose-500/10 border border-rose-500/30 p-3 text-xs text-rose-500">
          {error}
        </div>
      )}

      {successMsg && (
        <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-3 text-xs text-emerald-600 dark:text-emerald-300 flex items-start gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium transition"
        >
          {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
          Store Verified Outcome in Hindsight
        </button>
      </div>
    </form>
  );
}
