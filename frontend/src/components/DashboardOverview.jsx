import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  ArrowRight,
  CheckCircle2,
  DollarSign,
  ShoppingCart,
  Sparkles,
  Users,
} from 'lucide-react';

const SAMPLE_QUESTIONS = [
  'Show the top 5 customers by total purchase amount.',
  'Find the total sales for each city.',
  'Which products have the highest sales?',
  'Find customers who have never placed an order.',
  'Show monthly revenue for 2025.',
  'Compare completed and failed transactions.',
];

export default function DashboardOverview({ stats, onQuickAsk, isDark }) {
  const completedTx = stats?.transaction_breakdown?.find((t) => t.status === 'Completed')?.count || 0;
  const failedTx = stats?.transaction_breakdown?.find((t) => t.status === 'Failed')?.count || 0;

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
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">
          Analytics Overview
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Real-time metrics queried directly from the company SQLite database.
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            Total Customers
            <Users className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900 dark:text-slate-100">
            {stats?.total_customers ?? '—'}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            Total Orders
            <ShoppingCart className="w-4 h-4 text-sky-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900 dark:text-slate-100">
            {stats?.total_orders ?? '—'}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            Total Order Revenue
            <DollarSign className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900 dark:text-slate-100">
            {stats?.total_revenue != null
              ? `$${Number(stats.total_revenue).toLocaleString(undefined, { minimumFractionDigits: 2 })}`
              : '—'}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            Transactions (OK / Failed)
            <CheckCircle2 className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900 dark:text-slate-100">
            {stats ? `${completedTx} / ${failedTx}` : '—'}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100 mb-3">
            2025 Monthly Revenue Trend
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={stats?.monthly_revenue_2025 || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="month" tick={{ fill: axisTick, fontSize: 11 }} />
                <YAxis tick={{ fill: axisTick, fontSize: 11 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line
                  type="monotone"
                  dataKey="revenue"
                  stroke="#4f46e5"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100 mb-3">
            Top Cities by Sales
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats?.top_cities || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="city" tick={{ fill: axisTick, fontSize: 11 }} />
                <YAxis tick={{ fill: axisTick, fontSize: 11 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="total_sales" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Quick Ask Prompts */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100 mb-3">
          <Sparkles className="w-4 h-4 text-indigo-500" />
          Try an Example Question
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
          {SAMPLE_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => onQuickAsk(q)}
              className="flex items-center justify-between gap-2 text-left px-3.5 py-2.5 rounded-lg border border-slate-200 dark:border-slate-800 hover:border-indigo-400 dark:hover:border-indigo-500 hover:bg-indigo-50/40 dark:hover:bg-indigo-950/30 transition-colors text-sm text-slate-700 dark:text-slate-200"
            >
              <span>{q}</span>
              <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
