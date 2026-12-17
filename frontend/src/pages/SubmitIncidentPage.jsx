import React, { useEffect, useState } from "react";
import { Loader2, Send, Sparkles, Terminal } from "lucide-react";
import { api } from "../api/client";

const INITIAL_FORM = {
  title: "",
  service_name: "",
  severity: "high",
  timestamp: "",
  model: "openai/gpt-oss-120b",
  description: "",
  error_logs: "",
  stack_trace: "",
};

export function SubmitIncidentPage({ health, onAnalyzed }) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [samples, setSamples] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const models = health?.available_models || ["openai/gpt-oss-120b", "qwen/qwen3-32b"];

  useEffect(() => {
    api
      .getSamples()
      .then((data) => setSamples(data.samples || []))
      .catch(() => setSamples([]));
  }, []);

  const loadSample = (sample) => {
    setError(null);
    setForm((prev) => ({
      ...prev,
      title: sample.title || "",
      service_name: sample.service_name || "",
      severity: sample.severity || "high",
      timestamp: sample.timestamp ? sample.timestamp.slice(0, 16) : "",
      description: sample.description || "",
      error_logs: sample.error_logs || "",
      stack_trace: sample.stack_trace || "",
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        title: form.title,
        service_name: form.service_name,
        severity: form.severity,
        description: form.description,
        error_logs: form.error_logs,
        stack_trace: form.stack_trace,
        model: form.model || undefined,
        timestamp: form.timestamp ? new Date(form.timestamp).toISOString() : undefined,
      };
      const result = await api.submitIncident(payload);
      onAnalyzed(result);
    } catch (err) {
      setError(err.message || "Failed to analyze incident.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Sample Incidents Bar */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-indigo-500" />
          <h2 className="text-sm font-semibold">Load Realistic Sample Incident</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {samples.map((sample) => (
            <button
              key={sample.sample_id}
              type="button"
              onClick={() => loadSample(sample)}
              className="text-left rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 hover:border-indigo-500 p-3 transition space-y-1"
            >
              <div className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400">
                {sample.scenario_role}
              </div>
              <div className="text-xs font-medium line-clamp-2">{sample.title}</div>
              <div className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                {sample.service_name} • {sample.severity}
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Incident Submission Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-5"
      >
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
          <Terminal className="w-5 h-5 text-indigo-500" />
          <div>
            <h2 className="text-base font-semibold">Submit Software Incident</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              IncidentMind recalls similar Hindsight memories, analyzes logs with Groq, and stores the
              incident persistently.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Incident Title *
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., PostgreSQL connection pool timeout in checkout-service"
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Service Name *
            </label>
            <input
              type="text"
              required
              value={form.service_name}
              onChange={(e) => setForm({ ...form, service_name: e.target.value })}
              placeholder="e.g., checkout-service"
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Severity *
              </label>
              <select
                value={form.severity}
                onChange={(e) => setForm({ ...form, severity: e.target.value })}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Groq Model
              </label>
              <select
                value={form.model}
                onChange={(e) => setForm({ ...form, model: e.target.value })}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Incident Timestamp (optional, defaults to UTC now)
            </label>
            <input
              type="datetime-local"
              value={form.timestamp}
              onChange={(e) => setForm({ ...form, timestamp: e.target.value })}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Incident Description &amp; Symptoms *
            </label>
            <textarea
              rows={3}
              required
              minLength={10}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe observed impact, latency spikes, HTTP errors, and recent deploys..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Error Logs
            </label>
            <textarea
              rows={6}
              value={form.error_logs}
              onChange={(e) => setForm({ ...form, error_logs: e.target.value })}
              placeholder="Paste raw service error logs..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-xs font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
              Stack Trace
            </label>
            <textarea
              rows={6}
              value={form.stack_trace}
              onChange={(e) => setForm({ ...form, stack_trace: e.target.value })}
              placeholder="Paste stack trace..."
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-xs font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3.5 text-xs text-rose-500">
            {error}
          </div>
        )}

        <div className="flex items-center justify-between pt-2">
          <button
            type="button"
            onClick={() => setForm(INITIAL_FORM)}
            className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-300"
          >
            Clear Form
          </button>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm font-medium shadow-sm transition"
          >
            {submitting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Recalling Hindsight &amp; Analyzing via Groq...
              </>
            ) : (
              <>
                <Send className="w-4 h-4" />
                Analyze &amp; Store in Hindsight
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
