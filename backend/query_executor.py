import os
import sqlite3
import time
from typing import Any, Dict, List

from database import get_sqlite_db_path
from sql_validator import MAX_RESULT_ROWS, SQLValidationError, validate_sql

QUERY_TIMEOUT_SECONDS = float(os.getenv("QUERY_TIMEOUT_SECONDS", "5.0"))


class QueryExecutionError(RuntimeError):
    """Raised when a validated SQL query fails during execution."""


def _read_only_authorizer(action: int, arg1: Any, arg2: Any, db_name: Any, trigger_name: Any) -> int:
    """SQLite C-level authorizer allowing only read operations."""
    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
    }
    if action in allowed_actions:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute_safe_query(sql: str) -> Dict[str, Any]:
    """
    Validate and execute a read-only SQL query against the SQLite database
    with timeout protection, read-only URI mode, and SQLite authorizer.
    """
    normalized_sql, referenced_tables = validate_sql(sql)

    db_path = get_sqlite_db_path()
    if not db_path.exists():
        raise QueryExecutionError(f"Database file not found at {db_path}")

    uri = f"file:{db_path.as_posix()}?mode=ro"
    start_time = time.perf_counter()

    def _progress_handler() -> int:
        if (time.perf_counter() - start_time) > QUERY_TIMEOUT_SECONDS:
            return 1  # Non-zero aborts query execution
        return 0

    conn = None
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=QUERY_TIMEOUT_SECONDS)
        conn.row_factory = sqlite3.Row
        conn.set_authorizer(_read_only_authorizer)
        conn.set_progress_handler(_progress_handler, 1000)

        cursor = conn.cursor()
        cursor.execute(normalized_sql)
        raw_rows = cursor.fetchmany(MAX_RESULT_ROWS)
        columns: List[str] = [desc[0] for desc in cursor.description] if cursor.description else []
        rows: List[Dict[str, Any]] = [dict(row) for row in raw_rows]

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "executed_sql": normalized_sql,
            "referenced_tables": referenced_tables,
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": len(rows) >= MAX_RESULT_ROWS,
            "execution_time_ms": elapsed_ms,
        }
    except sqlite3.OperationalError as exc:
        msg = str(exc)
        if "interrupted" in msg.lower():
            raise QueryExecutionError(
                f"Query exceeded the {QUERY_TIMEOUT_SECONDS}s execution timeout."
            ) from exc
        raise QueryExecutionError(f"SQLite execution error: {msg}") from exc
    except sqlite3.Error as exc:
        raise QueryExecutionError(f"Database error: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()
