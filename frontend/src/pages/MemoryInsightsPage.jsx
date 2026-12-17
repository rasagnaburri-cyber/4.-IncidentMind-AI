import React, { useState } from "react";
import { Brain, Loader2, Network, RefreshCw, Sparkles, Tag } from "lucide-react";
import { api } from "../api/client";

export function MemoryInsightsPage({ insights, loading, onRefresh }) {
  const [reflectQuery, setReflectQuery] = useState(
    "What recurring root causes and verified resolutions exist for database connection timeouts?"
  );
  const [reflecting, setReflecting] = useState(false);
  const [reflectResult, setReflectResult] = useState(null);
  const [reflectError, setReflectError] = useState(null);

  const handleReflect = async (e) => {
    e.preventDefault();
    setReflecting(true);
    setReflectError(null);
    try {
      const res = await api.reflectMemories(reflectQuery, "mid");
      setReflectResult(res);
    } catch (err) {
      setReflectError(err.message || "Hindsight reflect query failed");
    } finally {
      setReflecting(false);
    }
  };

  const stats = insights?.stats || {};
  const memories = insights?.memories || [];
  const entities = insights?.entities || [];
  const tags = insights?.tags || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Brain className="w-5 h-5 text-indigo-500" />
            Hindsight Persistent Memory Inspector
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Bank ID: <code className="font-mono">{insights?.bank_id || "incidentmind-incidents"}</code>{" "}
            • Inspect extracted facts, entities, and synthesized runbook reflections.
          </p>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Bank
        </button>
      </div>

      {!insights?.hindsight_connected && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-500">
          Hindsight is currently offline ({insights?.hindsight_error || "connection refused"}). Start
          Hindsight server or configure <code className="font-mono">HINDSIGHT_BASE_URL</code> in{" "}
          <code className="font-mono">.env</code>.
        </div>
      )}

      {/* Bank Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500 dark:text-slate-400">Memory Units (Nodes)</div>
          <div className="text-2xl font-bold mt-1">
            {stats.total_nodes ?? insights?.total_memories ?? 0}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500 dark:text-slate-400">Documents Stored</div>
          <div className="text-2xl font-bold mt-1">
            {stats.total_documents ?? insights?.documents_count ?? 0}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500 dark:text-slate-400">Knowledge Graph Links</div>
          <div className="text-2xl font-bold mt-1">{stats.total_links ?? 0}</div>
        </div>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500 dark:text-slate-400">Consolidated Observations</div>
          <div className="text-2xl font-bold mt-1">{stats.total_observations ?? 0}</div>
        </div>
      </div>

      {/* Interactive Hindsight Reflect */}
      <form
        onSubmit={handleReflect}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3"
      >
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-indigo-500" />
          <h3 className="text-sm font-semibold">Ask Hindsight Memory (`reflect`)</h3>
        </div>
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            required
            minLength={3}
            value={reflectQuery}
            onChange={(e) => setReflectQuery(e.target.value)}
            placeholder="Ask a question across all remembered incidents and resolutions..."
            className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            type="submit"
            disabled={reflecting}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium"
          >
            {reflecting && <Loader2 className="w-4 h-4 animate-spin" />}
            Reflect
          </button>
        </div>

        {reflectError && (
          <div className="rounded-lg bg-rose-500/10 border border-rose-500/30 p-3 text-xs text-rose-500">
            {reflectError}
          </div>
        )}

        {reflectResult && (
          <div className="rounded-lg border border-indigo-500/20 bg-indigo-500/5 p-4 space-y-3">
            <p className="text-sm whitespace-pre-wrap leading-relaxed">{reflectResult.answer}</p>
            {reflectResult.based_on?.length > 0 && (
              <div className="space-y-1.5 border-t border-indigo-500/20 pt-2">
                <div className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-300">
                  Grounded in Hindsight Facts ({reflectResult.based_on.length}):
                </div>
                {reflectResult.based_on.map((fact, idx) => (
                  <div key={idx} className="text-xs font-mono text-slate-600 dark:text-slate-300">
                    • [{fact.type || "memory"}] {fact.text}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </form>

      {/* Entities & Tags */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Network className="w-4 h-4 text-indigo-500" />
            Extracted Entities ({entities.length})
          </div>
          {entities.length === 0 ? (
            <p className="text-xs text-slate-500">No entities extracted yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {entities.map((ent, idx) => (
                <span
                  key={`${ent.name}-${idx}`}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
                >
                  <span>{ent.name}</span>
                  {ent.mention_count != null && (
                    <span className="text-[10px] text-indigo-500 font-bold">
                      ×{ent.mention_count}
                    </span>
                  )}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Tag className="w-4 h-4 text-emerald-500" />
            Memory Tags ({tags.length})
          </div>
          {tags.length === 0 ? (
            <p className="text-xs text-slate-500">No tags stored yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {tags.map((tag, idx) => (
                <span
                  key={`${tag}-${idx}`}
                  className="px-2.5 py-1 rounded-full text-xs bg-emerald-500/10 text-emerald-600 dark:text-emerald-300 border border-emerald-500/20 font-mono"
                >
                  {tag}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Stored Memory Units */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-semibold">
          Remembered Facts &amp; Experiences ({memories.length})
        </h3>
        {memories.length === 0 ? (
          <p className="text-xs text-slate-500 py-4">
            No memory units stored in Hindsight yet. Submit an incident to populate persistent memory.
          </p>
        ) : (
          <div className="space-y-2.5">
            {memories.map((mem) => (
              <div
                key={mem.id}
                className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3.5 space-y-1.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 font-mono text-[11px]">
                      {mem.type || "memory"}
                    </span>
                    {mem.document_id && (
                      <span className="font-mono text-slate-500">{mem.document_id}</span>
                    )}
                  </div>
                  <span className="font-mono text-[11px] text-slate-400">
                    {mem.occurred_start || mem.mentioned_at || ""}
                  </span>
                </div>
                <p className="text-slate-700 dark:text-slate-200 leading-relaxed">{mem.text}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
