import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  Database,
  History,
  LayoutDashboard,
  Loader2,
  Menu,
  MessageSquarePlus,
  Moon,
  Send,
  Sparkles,
  Sun,
  Terminal,
  X,
} from 'lucide-react';
import { api } from './api';
import DashboardOverview from './components/DashboardOverview';
import OptimizationPanel from './components/OptimizationPanel';
import QueryHistoryView from './components/QueryHistoryView';
import ResultChart from './components/ResultChart';
import ResultTable from './components/ResultTable';
import SchemaExplorer from './components/SchemaExplorer';
import SQLHighlighter from './components/SQLHighlighter';

const EXAMPLE_PROMPTS = [
  'Show the top 5 customers by total purchase amount.',
  'Find the total sales for each city.',
  'Which products have the highest sales?',
  'Find customers who have never placed an order.',
  'Show monthly revenue for 2025.',
  'Compare completed and failed transactions.',
];

function createSessionId() {
  return `sess_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
}

export default function App() {
  const [activeTab, setActiveTab] = useState('workspace');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isDark, setIsDark] = useState(() => {
    const saved = localStorage.getItem('sql_agent_theme');
    return saved ? saved === 'dark' : false;
  });

  const [sessionId, setSessionId] = useState(createSessionId);
  const [question, setQuestion] = useState('');
  const [directSql, setDirectSql] = useState('SELECT name, city, segment FROM customers ORDER BY name ASC LIMIT 10');
  const [inputMode, setInputMode] = useState('nl'); // 'nl' | 'sql'

  const [isLoading, setIsLoading] = useState(false);
  const [health, setHealth] = useState(null);
  const [schema, setSchema] = useState(null);
  const [schemaLoading, setSchemaLoading] = useState(false);
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  const [clearingHistory, setClearingHistory] = useState(false);

  const [conversationTurns, setConversationTurns] = useState([]);
  const [currentResult, setCurrentResult] = useState(null);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add('dark');
      localStorage.setItem('sql_agent_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('sql_agent_theme', 'light');
    }
  }, [isDark]);

  const showToast = useCallback((type, message) => {
    setToast({ type, message });
    setTimeout(() => {
      setToast((prev) => (prev?.message === message ? null : prev));
    }, 5000);
  }, []);

  const loadInitialData = useCallback(async () => {
    try {
      const [h, sc, st, hist] = await Promise.all([
        api.health(),
        api.getSchema(),
        api.getDashboardStats(),
        api.getHistory(),
      ]);
      setHealth(h);
      setSchema(sc);
      setStats(st);
      setHistory(hist);
    } catch (err) {
      showToast('error', `Backend connection error: ${err.message}`);
    }
  }, [showToast]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const refreshSchema = async () => {
    setSchemaLoading(true);
    try {
      const sc = await api.getSchema();
      setSchema(sc);
      showToast('success', 'Schema refreshed.');
    } catch (err) {
      showToast('error', err.message);
    } finally {
      setSchemaLoading(false);
    }
  };

  const refreshHistory = async () => {
    try {
      const hist = await api.getHistory();
      setHistory(hist);
    } catch {
      // non-fatal
    }
  };

  const handleAskQuestion = async (overrideQuestion) => {
    const q = (overrideQuestion ?? question).trim();
    if (!q) return;

    setActiveTab('workspace');
    setInputMode('nl');
    if (overrideQuestion) setQuestion(overrideQuestion);
    setIsLoading(true);

    try {
      const res = await api.ask(q, sessionId);
      if (res.status === 'clarification_needed') {
        setConversationTurns((prev) => [
          ...prev,
          { question: q, clarification: res.clarification_question },
        ]);
        setCurrentResult({
          question: q,
          clarification_question: res.clarification_question,
          explanation: res.explanation,
          sql: null,
          columns: [],
          rows: [],
          row_count: 0,
        });
        showToast('info', 'The agent needs clarification before generating SQL.');
      } else {
        setConversationTurns((prev) => [
          ...prev,
          { question: q, sql: res.sql, rowCount: res.row_count },
        ]);
        setCurrentResult(res);
        setQuestion('');
        await refreshHistory();
        showToast('success', `Returned ${res.row_count} rows in ${res.execution_time_ms} ms.`);
      }
    } catch (err) {
      showToast('error', err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRunCustomSql = async (sqlToRun) => {
    const sqlText = (sqlToRun ?? directSql).trim();
    if (!sqlText) return;

    setIsLoading(true);
    try {
      const res = await api.executeSql(sqlText);
      const exp = res.explanation_details;
      const explanationText = exp
        ? `${exp.summary} ${exp.join_explanation} ${exp.aggregation_explanation} ${exp.result_description}`
        : 'Executed custom read-only SQL query.';
      setCurrentResult({
        status: 'success',
        question: 'Direct SQL Execution',
        sql: res.executed_sql,
        explanation: explanationText,
        columns: res.columns,
        rows: res.rows,
        row_count: res.row_count,
        truncated: res.truncated,
        execution_time_ms: res.execution_time_ms,
        suggested_chart: res.suggested_chart,
        optimization: res.optimization,
      });
      showToast('success', `Executed SQL (${res.row_count} rows in ${res.execution_time_ms} ms).`);
    } catch (err) {
      showToast('error', err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewConversation = async () => {
    try {
      await api.resetConversation(sessionId);
    } catch {
      // ignore
    }
    setSessionId(createSessionId());
    setConversationTurns([]);
    setCurrentResult(null);
    setQuestion('');
    showToast('success', 'Started a new conversation.');
  };

  const handleClearHistory = async () => {
    setClearingHistory(true);
    try {
      await api.clearHistory();
      setHistory([]);
      showToast('success', 'Query history cleared.');
    } catch (err) {
      showToast('error', err.message);
    } finally {
      setClearingHistory(false);
    }
  };

  const handleRevisitHistory = async (item) => {
    setActiveTab('workspace');
    if (item.sql) {
      setIsLoading(true);
      try {
        const res = await api.executeSql(item.sql);
        setCurrentResult({
          status: 'success',
          question: item.question,
          sql: res.executed_sql,
          explanation: item.explanation,
          columns: res.columns,
          rows: res.rows,
          row_count: res.row_count,
          truncated: res.truncated,
          execution_time_ms: res.execution_time_ms,
          suggested_chart: item.suggested_chart || res.suggested_chart,
          optimization: res.optimization,
        });
      } catch (err) {
        showToast('error', err.message);
      } finally {
        setIsLoading(false);
      }
    }
  };

  const navItems = [
    { id: 'workspace', label: 'Query Workspace', Icon: Sparkles },
    { id: 'dashboard', label: 'Dashboard Overview', Icon: LayoutDashboard },
    { id: 'schema', label: 'Schema Explorer', Icon: Database },
    { id: 'history', label: 'Query History', Icon: History },
  ];

  const llmConfigured = health?.llm?.configured;

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-4 h-16 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center font-bold text-sm">
              SQ
            </div>
            <div>
              <div className="text-sm font-bold leading-tight">SQL Agent</div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400">
                Natural Language to SQL
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 rounded-md text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-3">
          <button
            type="button"
            onClick={handleNewConversation}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition-colors"
          >
            <MessageSquarePlus className="w-4 h-4" />
            New Conversation
          </button>
        </div>

        <nav className="flex-1 px-3 space-y-1">
          {navItems.map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => {
                setActiveTab(id);
                setSidebarOpen(false);
              }}
              className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                activeTab === id
                  ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
          <div className="px-2 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-500 dark:text-slate-400">Gemini LLM</span>
              <span
                className={`inline-flex items-center gap-1 font-medium ${
                  llmConfigured ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full ${
                    llmConfigured ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
                {llmConfigured ? 'Connected' : 'Key Missing'}
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setIsDark((d) => !d)}
            className="w-full flex items-center justify-between px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <span>{isDark ? 'Dark Mode' : 'Light Mode'}</span>
            {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Mobile Bar */}
        <header className="lg:hidden flex items-center justify-between px-4 h-14 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="p-1.5 rounded-md text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="font-semibold text-sm">SQL Agent</span>
          <button
            type="button"
            onClick={() => setIsDark((d) => !d)}
            className="p-1.5 rounded-md text-slate-600 dark:text-slate-300"
          >
            {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </header>

        <main className="flex-1 p-4 md:p-6 lg:p-8 max-w-6xl w-full mx-auto space-y-6">
          {/* API Key Setup Notice */}
          {health && !llmConfigured && (
            <div className="rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 p-4 flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <div className="text-xs md:text-sm text-amber-900 dark:text-amber-200 space-y-1">
                <div className="font-semibold">Gemini API Key Not Configured</div>
                <p>
                  Live Natural Language to SQL requires a Google Gemini API key. Copy{' '}
                  <code className="px-1.5 py-0.5 rounded bg-amber-100 dark:bg-amber-900/60">
                    backend/.env.example
                  </code>{' '}
                  to{' '}
                  <code className="px-1.5 py-0.5 rounded bg-amber-100 dark:bg-amber-900/60">
                    backend/.env
                  </code>{' '}
                  and set <code className="font-mono">GEMINI_API_KEY</code>. Meanwhile, you can use{' '}
                  <strong>Direct SQL Mode</strong>, <strong>Dashboard Overview</strong>, and{' '}
                  <strong>Schema Explorer</strong>.
                </p>
              </div>
            </div>
          )}

          {activeTab === 'workspace' && (
            <div className="space-y-6">
              {/* Header & Mode Switch */}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                    Ask Your Database
                  </h1>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Ask questions in plain English with conversational follow-ups, or run safe read-only SQLite queries.
                  </p>
                </div>

                <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-800 p-0.5 bg-white dark:bg-slate-900">
                  <button
                    type="button"
                    onClick={() => setInputMode('nl')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      inputMode === 'nl'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                    }`}
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    Ask AI
                  </button>
                  <button
                    type="button"
                    onClick={() => setInputMode('sql')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      inputMode === 'sql'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                    }`}
                  >
                    <Terminal className="w-3.5 h-3.5" />
                    Direct SQL
                  </button>
                </div>
              </div>

              {/* Conversation Context Pills */}
              {conversationTurns.length > 0 && inputMode === 'nl' && (
                <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 space-y-2">
                  <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                    <span className="font-medium">
                      Active Conversation Context ({conversationTurns.length} turn{conversationTurns.length === 1 ? '' : 's'})
                    </span>
                    <button
                      type="button"
                      onClick={handleNewConversation}
                      className="text-indigo-600 dark:text-indigo-400 hover:underline"
                    >
                      Reset context
                    </button>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {conversationTurns.map((t, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-xs text-slate-700 dark:text-slate-300"
                      >
                        <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                          #{idx + 1}
                        </span>
                        {t.question}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Input Box */}
              {inputMode === 'nl' ? (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleAskQuestion();
                  }}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 shadow-sm space-y-3"
                >
                  <textarea
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleAskQuestion();
                      }
                    }}
                    rows={2}
                    placeholder="Ask a question, e.g. 'Show the top 5 customers by total purchase amount' or follow up with 'Sort them alphabetically'..."
                    className="w-full resize-none bg-transparent text-sm md:text-base text-slate-900 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none"
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                    <div className="flex flex-wrap gap-1.5">
                      {EXAMPLE_PROMPTS.slice(0, 3).map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => handleAskQuestion(prompt)}
                          disabled={isLoading}
                          className="text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-indigo-50 hover:text-indigo-700 dark:hover:bg-indigo-950/60 dark:hover:text-indigo-300 transition-colors"
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                    <button
                      type="submit"
                      disabled={isLoading || !question.trim()}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium disabled:opacity-50 transition-colors"
                    >
                      {isLoading ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Analyzing...
                        </>
                      ) : (
                        <>
                          <Send className="w-4 h-4" />
                          Ask AI
                        </>
                      )}
                    </button>
                  </div>
                </form>
              ) : (
                <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 shadow-sm space-y-3">
                  <textarea
                    value={directSql}
                    onChange={(e) => setDirectSql(e.target.value)}
                    rows={4}
                    className="w-full rounded-lg bg-slate-950 text-slate-100 p-3 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    placeholder="Enter a read-only SQLite SELECT query..."
                  />
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500 dark:text-slate-400">
                      AST-validated read-only execution against SQLite.
                    </span>
                    <button
                      type="button"
                      onClick={() => handleRunCustomSql()}
                      disabled={isLoading || !directSql.trim()}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium disabled:opacity-50"
                    >
                      {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Terminal className="w-4 h-4" />}
                      Run SQL
                    </button>
                  </div>
                </div>
              )}

              {/* Results Area */}
              {currentResult && (
                <div className="space-y-5">
                  {currentResult.clarification_question && (
                    <div className="rounded-xl border border-sky-200 dark:border-sky-800 bg-sky-50 dark:bg-sky-950/30 p-4 text-sm text-sky-900 dark:text-sky-200">
                      <div className="font-semibold mb-1">Clarification Needed</div>
                      <p>{currentResult.clarification_question}</p>
                    </div>
                  )}

                  {currentResult.sql && (
                    <SQLHighlighter
                      sql={currentResult.sql}
                      onRunCustomSql={handleRunCustomSql}
                      isRunning={isLoading}
                    />
                  )}

                  {currentResult.explanation && (
                    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
                      <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100">
                        <BookOpen className="w-4 h-4 text-indigo-500" />
                        Query Explanation
                      </div>
                      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed whitespace-pre-line">
                        {currentResult.explanation}
                      </p>
                    </div>
                  )}

                  {currentResult.columns?.length > 0 && (
                    <ResultChart
                      columns={currentResult.columns}
                      rows={currentResult.rows}
                      suggestedChart={currentResult.suggested_chart}
                      isDark={isDark}
                    />
                  )}

                  {currentResult.columns?.length > 0 && (
                    <ResultTable
                      columns={currentResult.columns}
                      rows={currentResult.rows}
                      rowCount={currentResult.row_count}
                      executionTimeMs={currentResult.execution_time_ms}
                      truncated={currentResult.truncated}
                    />
                  )}

                  {currentResult.optimization && (
                    <OptimizationPanel optimization={currentResult.optimization} />
                  )}
                </div>
              )}
            </div>
          )}

          {activeTab === 'dashboard' && (
            <DashboardOverview
              stats={stats}
              onQuickAsk={(q) => handleAskQuestion(q)}
              isDark={isDark}
            />
          )}

          {activeTab === 'schema' && (
            <SchemaExplorer
              schema={schema}
              onRefresh={refreshSchema}
              isLoading={schemaLoading}
            />
          )}

          {activeTab === 'history' && (
            <QueryHistoryView
              history={history}
              onRevisit={handleRevisitHistory}
              onClear={handleClearHistory}
              isClearing={clearingHistory}
            />
          )}
        </main>
      </div>

      {/* Toast Notification */}
      {toast && (
        <div
          className={`fixed bottom-4 right-4 z-50 max-w-md rounded-xl px-4 py-3 shadow-lg border text-sm font-medium flex items-center gap-2.5 ${
            toast.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-800 dark:bg-red-950 dark:border-red-800 dark:text-red-200'
              : toast.type === 'info'
              ? 'bg-sky-50 border-sky-200 text-sky-800 dark:bg-sky-950 dark:border-sky-800 dark:text-sky-200'
              : 'bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-950 dark:border-emerald-800 dark:text-emerald-200'
          }`}
        >
          <span className="flex-1">{toast.message}</span>
          <button type="button" onClick={() => setToast(null)} className="opacity-70 hover:opacity-100">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
