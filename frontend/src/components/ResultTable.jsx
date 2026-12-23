import React from 'react';
import { Table as TableIcon } from 'lucide-react';

export default function ResultTable({ columns, rows, rowCount, executionTimeMs, truncated }) {
  if (!columns || columns.length === 0) {
    return null;
  }

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/80">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
          <TableIcon className="w-4 h-4 text-indigo-500" />
          Query Results
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
          <span>
            <strong className="text-slate-700 dark:text-slate-200">{rowCount}</strong> row{rowCount === 1 ? '' : 's'}
          </span>
          {executionTimeMs != null && (
            <span>
              Executed in <strong className="text-slate-700 dark:text-slate-200">{executionTimeMs} ms</strong>
            </span>
          )}
          {truncated && (
            <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 font-medium">
              Limit reached
            </span>
          )}
        </div>
      </div>

      {rows.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-500 dark:text-slate-400">
          Query executed successfully, but returned 0 matching rows.
        </div>
      ) : (
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="sticky top-0 bg-slate-100 dark:bg-slate-800/95 text-slate-600 dark:text-slate-300 text-xs uppercase tracking-wider">
              <tr>
                {columns.map((col) => (
                  <th key={col} className="px-4 py-2.5 font-semibold border-b border-slate-200 dark:border-slate-700 whitespace-nowrap">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {rows.map((row, rIdx) => (
                <tr
                  key={rIdx}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                >
                  {columns.map((col) => {
                    const val = row[col];
                    const isNum = typeof val === 'number';
                    return (
                      <td
                        key={col}
                        className={`px-4 py-2.5 whitespace-nowrap ${
                          isNum
                            ? 'font-mono text-slate-800 dark:text-slate-200'
                            : 'text-slate-700 dark:text-slate-300'
                        }`}
                      >
                        {val === null || val === undefined ? (
                          <span className="text-slate-400 italic">NULL</span>
                        ) : typeof val === 'boolean' ? (
                          val ? 'true' : 'false'
                        ) : (
                          String(val)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
