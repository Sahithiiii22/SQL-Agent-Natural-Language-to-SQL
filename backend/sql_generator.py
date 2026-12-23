import os
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
import sqlglot
from sqlglot import exp

from conversation import conversation_memory
from schema_inspector import format_schema_for_llm

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class LLMNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or unconfigured."""


class LLMGenerationError(RuntimeError):
    """Raised when the Gemini API call fails or returns unusable output."""


class SQLGenerationOutput(BaseModel):
    sql: Optional[str] = Field(
        default=None,
        description="A single valid, read-only SQLite SELECT query (or WITH CTE + SELECT). Null if clarification is needed.",
    )
    explanation: str = Field(
        description=(
            "Detailed explanation of what the query does, which tables are involved, "
            "why JOINs are used, what GROUP BY/aggregates do, and what the final result represents."
        )
    )
    needs_clarification: bool = Field(
        default=False,
        description="True if the user's question is too ambiguous or references concepts not in the schema.",
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="A concise clarifying question for the user when needs_clarification is True.",
    )
    suggested_chart: Literal["table", "bar", "line", "pie"] = Field(
        default="table",
        description="Best visualization type: 'line' for time series, 'bar' for category comparisons, 'pie' for small proportions, 'table' for detailed lists.",
    )


class SQLExplanationOutput(BaseModel):
    summary: str = Field(description="Plain-English summary of what the SQL query does.")
    tables_involved: List[str] = Field(description="List of tables referenced by the query.")
    join_explanation: str = Field(description="Why JOINs are used or 'No JOINs required' if single-table.")
    aggregation_explanation: str = Field(
        description="What GROUP BY, HAVING, or aggregate functions (SUM, COUNT, AVG, etc.) do, or 'No aggregation used'."
    )
    result_description: str = Field(description="What each row of the final result represents.")


SYSTEM_PROMPT = """You are a senior SQLite database engineer and Text-to-SQL assistant.
Your job is to translate natural language questions into accurate, read-only SQLite queries.

STRICT RULES:
1. Inspect the provided database schema carefully before writing SQL.
2. Use ONLY existing tables and columns from the schema. Never invent or hallucinate table or column names.
3. Generate syntactically valid SQLite SQL (e.g., use strftime('%Y-%m', order_date) for monthly grouping, not DATE_TRUNC).
4. Generate ONLY read-only SELECT queries (or WITH ... SELECT). NEVER generate INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA, or ATTACH.
5. Use explicit JOIN ... ON conditions based on the foreign key relationships in the schema.
6. Handle conversational follow-ups (e.g., "Sort them alphabetically", "Filter only completed ones", "Show top 3 instead") by updating the previous SQL query from the conversation history.
7. If the question is genuinely ambiguous or asks about data not present in the schema, set needs_clarification=True and ask a clear clarification_question instead of guessing.
8. In your explanation, clearly cover:
   - What the query does
   - Which tables are involved
   - Why JOINs are required (if any)
   - What GROUP BY / aggregate functions do (if any)
   - What the final result represents
9. Recommend the most appropriate visualization: 'line' for time-series trends, 'bar' for ranked/categorical comparisons, 'pie' for proportional breakdowns (<= 8 slices), or 'table' for detailed records.
"""


def get_api_key_status() -> Dict[str, Any]:
    load_dotenv(BASE_DIR / ".env", override=True)
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()
    configured = bool(api_key and api_key != "your_gemini_api_key_here")
    return {
        "configured": configured,
        "model": model,
        "message": (
            "Google Gemini API key is configured."
            if configured
            else "GEMINI_API_KEY is not configured. Copy backend/.env.example to backend/.env and set your GEMINI_API_KEY."
        ),
    }


def _get_llm() -> ChatGoogleGenerativeAI:
    status = get_api_key_status()
    if not status["configured"]:
        raise LLMNotConfiguredError(status["message"])

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = status["model"]
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0,
    )


def generate_sql_from_question(question: str, session_id: str) -> SQLGenerationOutput:
    """Generate a SQLite query, explanation, and chart suggestion from natural language."""
    llm = _get_llm()
    schema_text = format_schema_for_llm()
    history_text = conversation_memory.format_context_for_prompt(session_id)

    user_prompt = (
        f"DATABASE SCHEMA:\n{schema_text}\n\n"
        f"CONVERSATION CONTEXT:\n{history_text}\n\n"
        f"USER QUESTION:\n{question}\n\n"
        "Generate the structured response."
    )

    try:
        structured_llm = llm.with_structured_output(SQLGenerationOutput)
        result = structured_llm.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ]
        )
        if not isinstance(result, SQLGenerationOutput):
            raise LLMGenerationError("LLM returned an unexpected response structure.")
        return result
    except LLMNotConfiguredError:
        raise
    except Exception as exc:
        raise LLMGenerationError(f"Gemini API error: {exc}") from exc


def explain_sql_query(sql: str) -> Dict[str, Any]:
    """Explain an arbitrary SQL query using Gemini if configured, or AST structural analysis otherwise."""
    status = get_api_key_status()
    if status["configured"]:
        llm = _get_llm()
        schema_text = format_schema_for_llm()
        prompt = (
            f"DATABASE SCHEMA:\n{schema_text}\n\n"
            f"SQL QUERY TO EXPLAIN:\n{sql}\n\n"
            "Explain this SQL query clearly for an analyst."
        )
        try:
            structured_llm = llm.with_structured_output(SQLExplanationOutput)
            res = structured_llm.invoke(
                [
                    SystemMessage(
                        content="You are a senior SQL educator. Explain SQLite queries clearly and accurately."
                    ),
                    HumanMessage(content=prompt),
                ]
            )
            return {
                "source": "gemini",
                "summary": res.summary,
                "tables_involved": res.tables_involved,
                "join_explanation": res.join_explanation,
                "aggregation_explanation": res.aggregation_explanation,
                "result_description": res.result_description,
            }
        except Exception:
            pass

    # Fallback: deterministic AST structural explanation
    ast = sqlglot.parse_one(sql, read="sqlite")
    tables = sorted({t.name for t in ast.find_all(exp.Table) if t.name})
    joins = list(ast.find_all(exp.Join))
    group_by = ast.find(exp.Group)
    aggs = [type(a).__name__.upper() for a in ast.find_all(exp.AggFunc)]

    return {
        "source": "ast_structural",
        "summary": f"Executes a read-only SELECT query across {', '.join(tables) or 'the database'}.",
        "tables_involved": tables,
        "join_explanation": (
            f"Uses {len(joins)} JOIN clause(s) to combine related records across tables."
            if joins
            else "No JOINs required; queries a single table."
        ),
        "aggregation_explanation": (
            f"Groups rows and computes {', '.join(sorted(set(aggs))) or 'aggregated'} metrics."
            if group_by or aggs
            else "No GROUP BY or aggregate functions used; returns row-level records."
        ),
        "result_description": "Returns matching rows from the SQLite database up to the configured row limit.",
    }


def infer_chart_type(
    columns: List[str],
    rows: List[Dict[str, Any]],
    llm_suggestion: str = "table",
) -> str:
    """Validate and refine the suggested chart type based on actual query result shape."""
    if not rows or len(columns) < 2:
        return "table"

    sample = rows[0]
    numeric_cols = [
        c for c in columns if isinstance(sample.get(c), (int, float)) and not isinstance(sample.get(c), bool)
    ]
    non_numeric_cols = [c for c in columns if c not in numeric_cols]

    if not numeric_cols or not non_numeric_cols:
        return "table"

    # If the first non-numeric column looks like a date/month, prefer line chart
    first_label = non_numeric_cols[0].lower()
    if any(k in first_label for k in ("month", "date", "year", "day", "week")):
        return "line" if len(rows) > 1 else "bar"

    if llm_suggestion == "pie" and 2 <= len(rows) <= 8:
        return "pie"
    if llm_suggestion in ("bar", "line", "pie"):
        if llm_suggestion == "pie" and len(rows) > 8:
            return "bar"
        return llm_suggestion

    return "bar" if len(rows) <= 20 else "table"
