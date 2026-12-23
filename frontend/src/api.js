const API_BASE = '/api';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = data.detail || data.message || `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request('/health'),
  getSchema: () => request('/schema'),
  getDashboardStats: () => request('/dashboard-stats'),
  ask: (question, sessionId) =>
    request('/ask', {
      method: 'POST',
      body: JSON.stringify({ question, session_id: sessionId }),
    }),
  executeSql: (sql) =>
    request('/execute-sql', {
      method: 'POST',
      body: JSON.stringify({ sql }),
    }),
  explainSql: (sql) =>
    request('/explain', {
      method: 'POST',
      body: JSON.stringify({ sql }),
    }),
  optimizeSql: (sql) =>
    request('/optimize', {
      method: 'POST',
      body: JSON.stringify({ sql }),
    }),
  getHistory: (limit = 50) => request(`/history?limit=${limit}`),
  clearHistory: () => request('/history', { method: 'DELETE' }),
  resetConversation: (sessionId) =>
    request('/conversation/reset', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId }),
    }),
};
