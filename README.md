# SQL Agent – Natural Language to SQL

A full-stack app that lets you query a SQLite database using plain English instead of writing SQL by hand. Built with **FastAPI**, **LangChain**, **Google Gemini**, **SQLAlchemy**, **React**, **Tailwind CSS**, and **Recharts**.

## What it does

- **Natural Language to SQL:** Type a question (e.g. *"Show the top 5 customers by total purchase amount"*) and get a SQLite query, explanation, table results, and a matching chart.
- **Follow-up questions:** Keeps track of your current session so you can follow up with *"Sort them alphabetically"* or *"Only show 2025"* without repeating yourself.
- **Read-only SQL validation:** Parses every query with `sqlglot` before execution to block `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `PRAGMA`, and multi-statement queries. Also runs SQLite in `?mode=ro` with a C-level authorizer and a 5-second timeout.
- **Query plan analysis:** Runs `EXPLAIN QUERY PLAN` to spot full table scans, temporary B-trees, `SELECT *`, or unindexed `WHERE` filters, and suggests `CREATE INDEX` statements.
- **Auto visualizations:** Suggests and renders Bar, Line, or Pie charts with Recharts, or falls back to a table when appropriate.
- **Schema Explorer & History:** Browse the 5 sample tables (`customers`, `orders`, `products`, `transactions`, `employees`), inspect foreign keys/indexes, and revisit past queries.

## Architecture

```mermaid
flowchart LR
    UI["React + Tailwind UI"] --> API["FastAPI (main.py)"]
    API --> Mem["Session Memory"]
    API --> Schema["Schema Inspector"]
    Schema --> LLM["LangChain + Gemini"]
    Mem --> LLM
    LLM --> Val["sqlglot AST Validator"]
    Val --> Exec["Read-Only SQLite Executor"]
    Val --> Opt["EXPLAIN QUERY PLAN Optimizer"]
    Exec --> DB[("sql_agent.db")]
    Opt --> DB
    API --> Hist[("history.db")]
```

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn, SQLAlchemy, SQLite, LangChain (`langchain-google-genai`), `sqlglot`, Pytest
- **Frontend:** React 18, Vite, Tailwind CSS, Recharts, Lucide Icons

## Project Structure

```text
SQL-Agent/
├── backend/
│   ├── main.py               # FastAPI routes
│   ├── database.py           # DB connections (business DB + history DB)
│   ├── models.py             # SQLAlchemy models
│   ├── seed_data.py          # Sample data initializer
│   ├── schema_inspector.py   # Reads tables, columns, PKs, FKs, row counts
│   ├── sql_generator.py      # LangChain + Gemini prompt & structured output
│   ├── sql_validator.py      # sqlglot AST safety checks & row limits
│   ├── query_executor.py     # Read-only SQLite runner with timeout
│   ├── query_optimizer.py    # EXPLAIN QUERY PLAN analyzer
│   ├── conversation.py       # Multi-turn session memory
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/test_backend.py
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── api.js
    │   └── components/
    │       ├── DashboardOverview.jsx
    │       ├── OptimizationPanel.jsx
    │       ├── QueryHistoryView.jsx
    │       ├── ResultChart.jsx
    │       ├── ResultTable.jsx
    │       ├── SchemaExplorer.jsx
    │       └── SQLHighlighter.jsx
    └── package.json
```

## Setup

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example` and add your Gemini API key:

```bash
cp .env.example .env
```

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
DATABASE_URL=sqlite:///./sql_agent.db
QUERY_TIMEOUT_SECONDS=5.0
MAX_RESULT_ROWS=500
```

Start the API server (this automatically creates and seeds `sql_agent.db`):

```bash
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Running Tests

```bash
cd backend
pytest tests/test_backend.py -v
```

## Example Questions

- `Show the top 5 customers by total purchase amount.`
- `Find the total sales for each city.`
- `Which products have the highest sales?`
- `Find customers who have never placed an order.`
- `Show monthly revenue for 2025.`
- `Compare completed and failed transactions.`
- Follow-up: `Show all customers from Hyderabad.` → `Sort them alphabetically.`
