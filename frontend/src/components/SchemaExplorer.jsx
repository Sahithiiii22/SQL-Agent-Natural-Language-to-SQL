import React from 'react';
import { Database, Key, Link2, RefreshCw } from 'lucide-react';

export default function SchemaExplorer({ schema, onRefresh, isLoading }) {
  if (!schema) {
    return (
      <div className="p-8 text-center text-sm text-slate-500 dark:text-slate-400">
        Loading database schema...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">
            Database Schema Explorer
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Live SQLite schema with {schema.tables?.length || 0} tables and{' '}
            {schema.relationships?.length || 0} foreign key relationships.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={isLoading}
          className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh Schema
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {schema.tables?.map((table) => (
          <div
            key={table.name}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden"
          >
            <div className="flex items-center justify-between px-4 py-3 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4 text-indigo-500" />
                <span className="font-mono text-sm font-semibold text-slate-800 dark:text-slate-100">
                  {table.name}
                </span>
              </div>
              <span className="text-xs px-2 py-0.5 rounded-full bg-slate-200/70 dark:bg-slate-700 text-slate-700 dark:text-slate-200 font-medium">
                {table.row_count} rows
              </span>
            </div>

            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {table.columns.map((col) => (
                <div
                  key={col.name}
                  className="flex items-center justify-between px-4 py-2 text-xs"
                >
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-medium text-slate-800 dark:text-slate-200">
                      {col.name}
                    </span>
                    {col.primary_key && (
                      <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 font-medium">
                        <Key className="w-2.5 h-2.5" />
                        PK
                      </span>
                    )}
                    {col.foreign_key && (
                      <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300 font-medium">
                        <Link2 className="w-2.5 h-2.5" />
                        {col.foreign_key}
                      </span>
                    )}
                    {col.indexed && !col.primary_key && (
                      <span className="px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300 font-medium">
                        IDX
                      </span>
                    )}
                  </div>
                  <span className="font-mono text-slate-500 dark:text-slate-400">
                    {col.type}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
