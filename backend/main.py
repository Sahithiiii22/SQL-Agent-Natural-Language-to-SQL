import json
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from conversation import ConversationTurn, conversation_memory
from database import get_history_db
from models import QueryHistory
from query_executor import QueryExecutionError, execute_safe_query
from query_optimizer import analyze_query_plan
from schema_inspector import get_database_schema
from seed_data import init_db
from sql_generator import (
    LLMGenerationError,
    LLMNotConfiguredError,
    explain_sql_query,
    generate_sql_from_question,
    get_api_key_status,
    infer_chart_type,
)
from sql_validator import SQLValidationError, validate_sql


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SQL Agent – Natural Language to SQL",
    description="AI-powered Natural Language to SQLite query engine with LangChain, Gemini, validation, explanation, and EXPLAIN QUERY PLAN optimization.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic Request / Response Models ---

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=80)


class GenerateSQLRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=80)


class SQLRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=5000)


class ResetSessionRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=80)


# --- Helper ---

def _save_history(
    db: Session,
    session_id: str,
    question: str,
    generated_sql: Optional[str],
    explanation: Optional[str],
    row_count: int,
    execution_time_ms: Optional[float],
    suggested_chart: Optional[str],
    status: str,
    error_message: Optional[str] = None,
    result_snapshot: Optional[Dict[str, Any]] = None,
) -> int:
    record = QueryHistory(
        session_id=session_id,
        question=question,
        generated_sql=generated_sql,
        explanation=explanation,
        row_count=row_count,
        execution_time_ms=execution_time_ms,
        suggested_chart=suggested_chart,
        status=status,
        error_message=error_message,
        result_snapshot_json=json.dumps(result_snapshot) if result_snapshot else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record.id


# --- Endpoints ---

@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    llm_status = get_api_key_status()
    return {
        "status": "ok",
        "database": "connected",
        "llm": llm_status,
    }


@app.get("/api/schema")
def read_schema() -> Dict[str, Any]:
    try:
        return get_database_schema()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to inspect schema: {exc}") from exc


@app.get("/api/dashboard-stats")
def dashboard_stats() -> Dict[str, Any]:
    """Return real-time KPI metrics computed directly from the SQLite database."""
    try:
        customers_res = execute_safe_query("SELECT COUNT(*) AS total_customers FROM customers")
        orders_res = execute_safe_query("SELECT COUNT(*) AS total_orders, COALESCE(SUM(total_amount), 0) AS total_revenue FROM orders")
        tx_res = execute_safe_query(
            "SELECT status, COUNT(*) AS count, COALESCE(SUM(amount), 0) AS total_amount FROM transactions GROUP BY status"
        )
        monthly_res = execute_safe_query(
            "SELECT strftime('%Y-%m', order_date) AS month, ROUND(SUM(total_amount), 2) AS revenue, COUNT(*) AS orders "
            "FROM orders WHERE strftime('%Y', order_date) = '2025' GROUP BY month ORDER BY month ASC"
        )
        top_cities_res = execute_safe_query(
            "SELECT c.city, ROUND(SUM(o.total_amount), 2) AS total_sales, COUNT(o.id) AS order_count "
            "FROM customers c JOIN orders o ON c.id = o.customer_id "
            "GROUP BY c.city ORDER BY total_sales DESC LIMIT 6"
        )

        return {
            "total_customers": customers_res["rows"][0]["total_customers"],
            "total_orders": orders_res["rows"][0]["total_orders"],
            "total_revenue": round(orders_res["rows"][0]["total_revenue"], 2),
            "transaction_breakdown": tx_res["rows"],
            "monthly_revenue_2025": monthly_res["rows"],
            "top_cities": top_cities_res["rows"],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load dashboard stats: {exc}") from exc


@app.post("/api/generate-sql")
def generate_sql_endpoint(req: GenerateSQLRequest) -> Dict[str, Any]:
    try:
        gen = generate_sql_from_question(req.question, req.session_id)
        if gen.needs_clarification or not gen.sql:
            return {
                "needs_clarification": True,
                "clarification_question": gen.clarification_question or gen.explanation,
                "sql": None,
                "explanation": gen.explanation,
                "suggested_chart": "table",
            }
        normalized_sql, referenced_tables = validate_sql(gen.sql)
        return {
            "needs_clarification": False,
            "clarification_question": None,
            "sql": normalized_sql,
            "referenced_tables": referenced_tables,
            "explanation": gen.explanation,
            "suggested_chart": gen.suggested_chart,
        }
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Generated SQL failed safety validation: {exc}") from exc
    except LLMGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/execute-sql")
def execute_sql_endpoint(req: SQLRequest) -> Dict[str, Any]:
    try:
        exec_res = execute_safe_query(req.sql)
        optimization = analyze_query_plan(exec_res["executed_sql"])
        explanation = explain_sql_query(exec_res["executed_sql"])
        chart_type = infer_chart_type(exec_res["columns"], exec_res["rows"])
        return {
            **exec_res,
            "suggested_chart": chart_type,
            "optimization": optimization,
            "explanation_details": explanation,
        }
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except QueryExecutionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/explain")
def explain_endpoint(req: SQLRequest) -> Dict[str, Any]:
    try:
        normalized_sql, _ = validate_sql(req.sql)
        return explain_sql_query(normalized_sql)
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/optimize")
def optimize_endpoint(req: SQLRequest) -> Dict[str, Any]:
    try:
        return analyze_query_plan(req.sql)
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/ask")
def ask_endpoint(req: AskRequest, history_db: Session = Depends(get_history_db)) -> Dict[str, Any]:
    question = req.question.strip()
    try:
        gen = generate_sql_from_question(question, req.session_id)
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LLMGenerationError as exc:
        _save_history(
            history_db, req.session_id, question, None, None, 0, None, "table", "error", str(exc)
        )
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if gen.needs_clarification or not gen.sql:
        clarification_msg = gen.clarification_question or gen.explanation
        conversation_memory.add_turn(
            req.session_id,
            ConversationTurn(question=question, sql=None, explanation=clarification_msg),
        )
        return {
            "status": "clarification_needed",
            "question": question,
            "clarification_question": clarification_msg,
            "explanation": gen.explanation,
            "sql": None,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "suggested_chart": "table",
        }

    try:
        exec_res = execute_safe_query(gen.sql)
        optimization = analyze_query_plan(exec_res["executed_sql"])
        chart_type = infer_chart_type(exec_res["columns"], exec_res["rows"], gen.suggested_chart)

        snapshot = {
            "columns": exec_res["columns"],
            "rows": exec_res["rows"][:100],
        }
        history_id = _save_history(
            db=history_db,
            session_id=req.session_id,
            question=question,
            generated_sql=exec_res["executed_sql"],
            explanation=gen.explanation,
            row_count=exec_res["row_count"],
            execution_time_ms=exec_res["execution_time_ms"],
            suggested_chart=chart_type,
            status="success",
            result_snapshot=snapshot,
        )

        conversation_memory.add_turn(
            req.session_id,
            ConversationTurn(
                question=question,
                sql=exec_res["executed_sql"],
                explanation=gen.explanation,
                columns=exec_res["columns"],
                row_count=exec_res["row_count"],
            ),
        )

        return {
            "status": "success",
            "history_id": history_id,
            "question": question,
            "sql": exec_res["executed_sql"],
            "referenced_tables": exec_res["referenced_tables"],
            "explanation": gen.explanation,
            "columns": exec_res["columns"],
            "rows": exec_res["rows"],
            "row_count": exec_res["row_count"],
            "truncated": exec_res["truncated"],
            "execution_time_ms": exec_res["execution_time_ms"],
            "suggested_chart": chart_type,
            "optimization": optimization,
        }

    except (SQLValidationError, QueryExecutionError) as exc:
        _save_history(
            history_db,
            req.session_id,
            question,
            gen.sql,
            gen.explanation,
            0,
            None,
            "table",
            "error",
            str(exc),
        )
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/history")
def get_history(limit: int = 50, history_db: Session = Depends(get_history_db)) -> List[Dict[str, Any]]:
    records = (
        history_db.query(QueryHistory)
        .order_by(QueryHistory.created_at.desc())
        .limit(min(limit, 200))
        .all()
    )
    items = []
    for r in records:
        snapshot = None
        if r.result_snapshot_json:
            try:
                snapshot = json.loads(r.result_snapshot_json)
            except json.JSONDecodeError:
                snapshot = None
        items.append(
            {
                "id": r.id,
                "session_id": r.session_id,
                "question": r.question,
                "sql": r.generated_sql,
                "explanation": r.explanation,
                "row_count": r.row_count,
                "execution_time_ms": r.execution_time_ms,
                "suggested_chart": r.suggested_chart,
                "status": r.status,
                "error_message": r.error_message,
                "result_snapshot": snapshot,
                "created_at": r.created_at.isoformat(),
            }
        )
    return items


@app.delete("/api/history")
def clear_history(history_db: Session = Depends(get_history_db)) -> Dict[str, Any]:
    deleted = history_db.query(QueryHistory).delete()
    history_db.commit()
    return {"deleted": deleted, "message": "Query history cleared."}


@app.post("/api/conversation/reset")
def reset_conversation(req: ResetSessionRequest) -> Dict[str, Any]:
    conversation_memory.reset_session(req.session_id)
    return {"status": "reset", "session_id": req.session_id}
