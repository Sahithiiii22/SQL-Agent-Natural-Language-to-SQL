import React, { useState } from 'react';
import { Check, Copy, Play, Pencil, X } from 'lucide-react';

const SQL_KEYWORDS = new Set([
  'SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER', 'CROSS',
  'ON', 'AS', 'AND', 'OR', 'NOT', 'IN', 'IS', 'NULL', 'GROUP', 'BY', 'ORDER',
  'ASC', 'DESC', 'HAVING', 'LIMIT', 'OFFSET', 'DISTINCT', 'WITH', 'UNION',
  'ALL', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'LIKE', 'BETWEEN', 'EXISTS',
  'COALESCE', 'ROUND', 'SUM', 'COUNT', 'AVG', 'MIN', 'MAX', 'STRFTIME',
]);

function tokenizeSql(sql) {
  const regex = /('[^']*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b|--[^\n]*)/g;
  const parts = [];
  let lastIndex = 0;
  let match;

  while ((match = regex.exec(sql)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: 'plain', text: sql.slice(lastIndex, match.index) });
    }
    const token = match[0];
    if (token.startsWith('--')) {
      parts.push({ type: 'comment', text: token });
    } else if (token.startsWith("'")) {
      parts.push({ type: 'string', text: token });
    } else if (/^\d/.test(token)) {
      parts.push({ type: 'number', text: token });
    } else if (SQL_KEYWORDS.has(token.toUpperCase())) {
      parts.push({ type: 'keyword', text: token });
    } else {
      parts.push({ type: 'plain', text: token });
    }
    lastIndex = regex.lastIndex;
  }

  if (lastIndex < sql.length) {
    parts.push({ type: 'plain', text: sql.slice(lastIndex) });
  }
  return parts;
}

export default function SQLHighlighter({ sql, onRunCustomSql, isRunning }) {
  const [copied, setCopied] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftSql, setDraftSql] = useState(sql || '');

  if (!sql) return null;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(sql);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleRun = () => {
    if (onRunCustomSql && draftSql.trim()) {
      onRunCustomSql(draftSql.trim());
      setEditing(false);
    }
  };

  const tokens = tokenizeSql(sql);

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-900 text-slate-100 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 bg-slate-950/60 border-b border-slate-800">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
          Generated SQLite Query
        </span>
        <div className="flex items-center gap-2">
          {onRunCustomSql && !editing && (
            <button
              type="button"
              onClick={() => {
                setDraftSql(sql);
                setEditing(true);
              }}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-slate-300 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <Pencil className="w-3.5 h-3.5" />
              Edit & Run
            </button>
          )}
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-slate-300 hover:text-white hover:bg-slate-800 transition-colors"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      </div>

      {editing ? (
        <div className="p-3 space-y-2">
          <textarea
            value={draftSql}
            onChange={(e) => setDraftSql(e.target.value)}
            rows={5}
            className="w-full rounded-lg bg-slate-950 border border-slate-700 p-3 text-sm font-mono text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setEditing(false)}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:bg-slate-800"
            >
              <X className="w-3.5 h-3.5" />
              Cancel
            </button>
            <button
              type="button"
              onClick={handleRun}
              disabled={isRunning}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              Run SQL
            </button>
          </div>
        </div>
      ) : (
        <pre className="p-4 text-sm font-mono overflow-x-auto leading-relaxed">
          <code>
            {tokens.map((part, idx) => {
              if (part.type === 'keyword') {
                return (
                  <span key={idx} className="text-sky-400 font-semibold">
                    {part.text}
                  </span>
                );
              }
              if (part.type === 'string') {
                return (
                  <span key={idx} className="text-emerald-400">
                    {part.text}
                  </span>
                );
              }
              if (part.type === 'number') {
                return (
                  <span key={idx} className="text-amber-300">
                    {part.text}
                  </span>
                );
              }
              if (part.type === 'comment') {
                return (
                  <span key={idx} className="text-slate-500 italic">
                    {part.text}
                  </span>
                );
              }
              return <span key={idx}>{part.text}</span>;
            })}
          </code>
        </pre>
      )}
    </div>
  );
}
