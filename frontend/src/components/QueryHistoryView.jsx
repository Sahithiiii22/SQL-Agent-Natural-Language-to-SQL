import React from 'react';
import { Clock, Play, Trash2, CheckCircle2, XCircle } from 'lucide-react';

export default function QueryHistoryView({ history, onRevisit, onClear, isClearing }) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">
            Query History
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Revisit previous natural language questions, generated SQL, and cached results.
          </p>
        </div>
        {history.length > 0 && (
          <button
            type="button"
            onClick={onClear}
            disabled={isClearing}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/30 text-xs font-medium text-red-700 dark:text-red-300 hover:bg-red-100 dark:hover:bg-red-900/40 disabled:opacity-50"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear History
          </button>
        )}
      </div>

      {history.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center text-sm text-slate-500 dark:text-slate-400">
          No queries recorded yet. Ask a question in the Query Workspace to get started.
        </div>
      ) : (
        <div className="space-y-3">
          {history.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    {item.status === 'success' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                    ) : (
                      <XCircle className="w-4 h-4 text-red-500 shrink-0" />
                    )}
                    <span className="font-medium text-slate-900 dark:text-slate-100 text-sm">
                      {item.question}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                    <span>{item.row_count} rows</span>
                    {item.execution_time_ms != null && <span>{item.execution_time_ms} ms</span>}
                  </div>
                </div>

                {item.sql && (
                  <button
                    type="button"
                    onClick={() => onRevisit(item)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium transition-colors"
                  >
                    <Play className="w-3.5 h-3.5" />
                    Open in Workspace
                  </button>
                )}
              </div>

              {item.sql && (
                <pre className="rounded-lg bg-slate-950 text-sky-300 p-3 text-xs font-mono overflow-x-auto">
                  {item.sql}
                </pre>
              )}
              {item.error_message && (
                <p className="text-xs text-red-600 dark:text-red-400">{item.error_message}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
