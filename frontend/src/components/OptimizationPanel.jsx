import React from 'react';
import { AlertTriangle, CheckCircle2, Gauge, Lightbulb } from 'lucide-react';

export default function OptimizationPanel({ optimization }) {
  if (!optimization) return null;

  const {
    is_optimized,
    assessment,
    plan_steps = [],
    summary = {},
    issues = [],
    suggestions = [],
    suggested_indexes = [],
    explain_guide,
  } = optimization;

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Gauge className="w-4 h-4 text-indigo-500" />
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Query Optimization &amp; EXPLAIN QUERY PLAN
          </h3>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
            is_optimized
              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300'
              : 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300'
          }`}
        >
          {is_optimized ? (
            <CheckCircle2 className="w-3.5 h-3.5" />
          ) : (
            <AlertTriangle className="w-3.5 h-3.5" />
          )}
          {is_optimized ? 'Plan Looks Efficient' : 'Optimization Opportunities'}
        </span>
      </div>

      <p className="text-sm text-slate-600 dark:text-slate-300">{assessment}</p>

      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-2.5">
          <div className="text-lg font-semibold text-slate-800 dark:text-slate-100">
            {summary.full_scans ?? 0}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400">Table Scans</div>
        </div>
        <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-2.5">
          <div className="text-lg font-semibold text-slate-800 dark:text-slate-100">
            {summary.index_searches ?? 0}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400">Index Searches</div>
        </div>
        <div className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-2.5">
          <div className="text-lg font-semibold text-slate-800 dark:text-slate-100">
            {summary.temp_btrees ?? 0}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400">Temp B-Trees</div>
        </div>
      </div>

      {plan_steps.length > 0 && (
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
            SQLite Execution Plan
          </div>
          <div className="rounded-lg bg-slate-950 text-slate-200 p-3 font-mono text-xs space-y-1 overflow-x-auto">
            {plan_steps.map((step, idx) => (
              <div key={idx}>
                <span className="text-slate-500">[{step.id}]</span> {step.detail}
              </div>
            ))}
          </div>
        </div>
      )}

      {issues.length > 0 && (
        <div className="space-y-1.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-amber-600 dark:text-amber-400">
            Detected Issues
          </div>
          <ul className="list-disc list-inside text-xs text-slate-600 dark:text-slate-300 space-y-1">
            {issues.map((issue, idx) => (
              <li key={idx}>{issue}</li>
            ))}
          </ul>
        </div>
      )}

      {suggestions.length > 0 && (
        <div className="space-y-1.5">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
            <Lightbulb className="w-3.5 h-3.5" />
            Recommendations
          </div>
          <ul className="list-disc list-inside text-xs text-slate-600 dark:text-slate-300 space-y-1">
            {suggestions.map((s, idx) => (
              <li key={idx}>{s}</li>
            ))}
          </ul>
        </div>
      )}

      {suggested_indexes.length > 0 && (
        <div className="space-y-1.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Suggested Indexes
          </div>
          <pre className="rounded-lg bg-slate-900 text-emerald-400 p-3 text-xs font-mono overflow-x-auto">
            {suggested_indexes.join('\n')}
          </pre>
        </div>
      )}

      {explain_guide && (
        <p className="text-xs text-slate-500 dark:text-slate-400 border-t border-slate-100 dark:border-slate-800 pt-2.5">
          {explain_guide}
        </p>
      )}
    </div>
  );
}
