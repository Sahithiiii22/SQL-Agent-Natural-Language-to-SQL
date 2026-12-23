import os
from typing import List, Set, Tuple
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from schema_inspector import ALLOWED_TABLES

MAX_RESULT_ROWS = int(os.getenv("MAX_RESULT_ROWS", "500"))

FORBIDDEN_NODE_TYPES = tuple(
    t
    for t in (
        getattr(exp, "Insert", None),
        getattr(exp, "Update", None),
        getattr(exp, "Delete", None),
        getattr(exp, "Drop", None),
        getattr(exp, "Alter", None),
        getattr(exp, "Create", None),
        getattr(exp, "Command", None),
        getattr(exp, "Merge", None),
        getattr(exp, "Commit", None),
        getattr(exp, "Rollback", None),
        getattr(exp, "Transaction", None),
        getattr(exp, "Pragma", None),
        getattr(exp, "Attach", None),
        getattr(exp, "Detach", None),
    )
    if t is not None
)

ALLOWED_ROOT_TYPES = tuple(
    t
    for t in (
        getattr(exp, "Select", None),
        getattr(exp, "Union", None),
        getattr(exp, "Intersect", None),
        getattr(exp, "Except", None),
    )
    if t is not None
)

FORBIDDEN_FUNCTIONS = {
    "load_extension",
    "fts3_tokenizer",
    "sqlite_compileoption_used",
    "edit",
}


class SQLValidationError(ValueError):
    """Raised when a SQL query fails safety or syntax validation."""


def validate_sql(sql: str, allowed_tables: Set[str] | None = None, max_rows: int = MAX_RESULT_ROWS) -> Tuple[str, List[str]]:
    """
    Validate a SQL query using sqlglot AST parsing.
    Ensures the query is strictly a single read-only SELECT/CTE statement
    referencing only allowed tables, and enforces a row limit.

    Returns:
        (normalized_sql, referenced_tables)
    """
    if not sql or not sql.strip():
        raise SQLValidationError("SQL query is empty.")

    cleaned = sql.strip()
    # Strip markdown code fences if accidentally passed
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = [ln for ln in lines if not ln.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()

    try:
        parsed_statements = sqlglot.parse(cleaned, read="sqlite")
    except ParseError as exc:
        raise SQLValidationError(f"Invalid SQL syntax: {exc}") from exc

    statements = [stmt for stmt in parsed_statements if stmt is not None]
    if len(statements) == 0:
        raise SQLValidationError("No SQL statement found.")
    if len(statements) > 1:
        raise SQLValidationError("Multiple SQL statements are not allowed. Only a single SELECT query is permitted.")

    ast = statements[0]

    if not isinstance(ast, ALLOWED_ROOT_TYPES):
        raise SQLValidationError(
            f"Only read-only SELECT queries are allowed. Detected statement type: {type(ast).__name__}."
        )

    # Walk the entire AST to catch nested forbidden nodes or dangerous functions
    for node in ast.walk():
        if isinstance(node, FORBIDDEN_NODE_TYPES):
            raise SQLValidationError(
                f"Forbidden SQL operation detected: {type(node).__name__}."
            )
        if isinstance(node, exp.Anonymous):
            func_name = (node.name or "").lower()
            if func_name in FORBIDDEN_FUNCTIONS:
                raise SQLValidationError(f"Forbidden SQL function detected: {func_name}.")

    # Collect CTE names so they are not mistaken for missing base tables
    cte_names: Set[str] = set()
    for cte in ast.find_all(exp.CTE):
        alias = cte.alias_or_name
        if alias:
            cte_names.add(alias.lower())

    valid_tables = {t.lower() for t in (allowed_tables or ALLOWED_TABLES)}
    referenced_tables: List[str] = []

    for table_node in ast.find_all(exp.Table):
        table_name = (table_node.name or "").strip()
        if not table_name:
            continue
        lower_name = table_name.lower()
        if lower_name in cte_names:
            continue
        if lower_name not in valid_tables:
            raise SQLValidationError(
                f"Unknown or unauthorized table '{table_name}'. Allowed tables: {', '.join(sorted(valid_tables))}."
            )
        if lower_name not in referenced_tables:
            referenced_tables.append(lower_name)

    # Enforce or cap LIMIT on the outer query
    existing_limit = ast.args.get("limit")
    if existing_limit is None:
        ast = ast.limit(max_rows)
    elif isinstance(existing_limit, exp.Limit) and isinstance(existing_limit.expression, exp.Literal):
        try:
            limit_val = int(existing_limit.expression.this)
            if limit_val > max_rows or limit_val <= 0:
                ast = ast.limit(max_rows)
        except ValueError:
            ast = ast.limit(max_rows)

    normalized_sql = ast.sql(dialect="sqlite")
    return normalized_sql, referenced_tables
