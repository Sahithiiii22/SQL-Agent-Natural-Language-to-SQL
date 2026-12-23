import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BarChart3, LineChart as LineIcon, PieChart as PieIcon } from 'lucide-react';

const CHART_COLORS = [
  '#4f46e5',
  '#0ea5e9',
  '#10b981',
  '#f59e0b',
  '#ef4444',
  '#8b5cf6',
  '#ec4899',
  '#14b8a6',
];

export default function ResultChart({ columns, rows, suggestedChart = 'bar', isDark = false }) {
  const [chartType, setChartType] = useState(suggestedChart === 'table' ? 'bar' : suggestedChart);

  useEffect(() => {
    setChartType(suggestedChart === 'table' ? 'bar' : suggestedChart);
  }, [suggestedChart, columns]);

  if (!rows || rows.length === 0 || !columns || columns.length < 2) {
    return null;
  }

  const sample = rows[0];
  const numericCols = columns.filter(
    (c) => typeof sample[c] === 'number' && !c.toLowerCase().endsWith('_id') && c.toLowerCase() !== 'id'
  );
  const labelCols = columns.filter((c) => !numericCols.includes(c));

  if (numericCols.length === 0 || labelCols.length === 0) {
    return null;
  }

  const xKey = labelCols[0];
  const yKeys = numericCols.slice(0, 3);
  const gridStroke = isDark ? '#1e293b' : '#e2e8f0';
  const axisTick = isDark ? '#94a3b8' : '#64748b';
  const tooltipStyle = {
    backgroundColor: isDark ? '#0f172a' : '#ffffff',
    borderColor: isDark ? '#334155' : '#e2e8f0',
    borderRadius: '0.5rem',
    color: isDark ? '#f1f5f9' : '#0f172a',
    fontSize: '12px',
  };

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Data Visualization
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Recommended: <span className="font-medium capitalize">{suggestedChart}</span>
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 bg-slate-50 dark:bg-slate-800">
          {[
            { id: 'bar', label: 'Bar', Icon: BarChart3 },
            { id: 'line', label: 'Line', Icon: LineIcon },
            { id: 'pie', label: 'Pie', Icon: PieIcon },
          ].map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setChartType(id)}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                chartType === id
                  ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {chartType === 'line' ? (
            <LineChart data={rows} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey={xKey} tick={{ fill: axisTick, fontSize: 12 }} />
              <YAxis tick={{ fill: axisTick, fontSize: 12 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              {yKeys.map((key, idx) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={CHART_COLORS[idx % CHART_COLORS.length]}
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                  activeDot={{ r: 5 }}
                />
              ))}
            </LineChart>
          ) : chartType === 'pie' ? (
            <PieChart>
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              <Pie
                data={rows.slice(0, 10)}
                dataKey={yKeys[0]}
                nameKey={xKey}
                cx="50%"
                cy="50%"
                outerRadius={95}
                label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
              >
                {rows.slice(0, 10).map((_entry, idx) => (
                  <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                ))}
              </Pie>
            </PieChart>
          ) : (
            <BarChart data={rows} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
              <XAxis dataKey={xKey} tick={{ fill: axisTick, fontSize: 12 }} />
              <YAxis tick={{ fill: axisTick, fontSize: 12 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              {yKeys.map((key, idx) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={CHART_COLORS[idx % CHART_COLORS.length]}
                  radius={[4, 4, 0, 0]}
                />
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
