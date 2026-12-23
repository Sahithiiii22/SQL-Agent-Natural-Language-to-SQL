import re
import sqlite3
from typing import Any, Dict, List, Set

import sqlglot
from sqlglot import exp

from database import get_sqlite_db_path
from schema_inspector import get_database_schema
from sql_validator import validate_sql


def analyze_query_plan(sql: str) -> Dict[str, Any]:
    """
    Run EXPLAIN QUERY PLAN on a validated SQLite query, inspect the actual execution plan,
    detect inefficiencies, and suggest indexes grounded strictly in the observed plan.
    """
    normalized_sql, referenced_tables = validate_sql(sql)

    db_path = get_sqlite_db_path()
    uri = f"file:{db_path.as_posix()}?mode=ro"

    plan_steps: List[Dict[str, Any]] = []
    conn = None
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=3.0)
        cursor = conn.cursor()
        cursor.execute(f"EXPLAIN QUERY PLAN {normalized_sql}")
        for row in cursor.fetchall():
            plan_steps.append(
                {
                    "id": row[0],
                    "parent": row[1],
                    "notused": row[2],
                    "detail": row[3],
                }
            )
    finally:
        if conn is not None:
            conn.close()

    schema = get_database_schema()
    indexed_columns: Dict[str, Set[str]] = {}
    table_columns: Dict[str, Set[str]] = {}
    for tbl in schema["tables"]:
        tname = tbl["name"].lower()
        indexed_columns[tname] = {c["name"].lower() for c in tbl["columns"] if c["indexed"]}
        table_columns[tname] = {c["name"].lower() for c in tbl["columns"]}

    details = [step["detail"] for step in plan_steps]
    full_scans: List[str] = []
    index_searches: List[str] = []
    temp_btrees: List[str] = []

    for d in details:
        upper_d = d.upper()
        if upper_d.startswith("SCAN "):
            full_scans.append(d)
        elif "SEARCH " in upper_d:
            index_searches.append(d)
        if "TEMP B-TREE" in upper_d:
            temp_btrees.append(d)

    issues: List[str] = []
    suggestions: List[str] = []
    suggested_indexes: List[str] = []

    ast = sqlglot.parse_one(normalized_sql, read="sqlite")

    # 1. Check for SELECT *
    has_select_star = any(isinstance(star, exp.Star) for star in ast.find_all(exp.Star))
    if has_select_star:
        issues.append("Query uses SELECT *, fetching all columns instead of only required fields.")
        suggestions.append("Explicitly list only the needed columns in SELECT to reduce I/O and enable covering indexes.")

    # 2. Check for leading wildcard LIKE '%...'
    for like_node in ast.find_all(exp.Like):
        pattern = like_node.expression
        if isinstance(pattern, exp.Literal) and isinstance(pattern.this, str):
            if pattern.this.startswith("%"):
                issues.append(f"Leading wildcard pattern LIKE '{pattern.this}' prevents B-tree index usage.")
                suggestions.append("Avoid leading '%' in LIKE filters when possible, or consider prefix matching / FTS5.")

    # 3. Inspect WHERE / JOIN columns that are not indexed
    # Map table aliases to actual table names
    alias_to_table: Dict[str, str] = {}
    for tbl_node in ast.find_all(exp.Table):
        tname = (tbl_node.name or "").lower()
        alias = (tbl_node.alias or tname).lower()
        if tname in table_columns:
            alias_to_table[alias] = tname
            alias_to_table[tname] = tname

    candidate_filter_cols: List[tuple[str, str]] = []
    for where_node in ast.find_all(exp.Where):
        for col_node in where_node.find_all(exp.Column):
            cname = (col_node.name or "").lower()
            t_ref = (col_node.table or "").lower()
            target_table = alias_to_table.get(t_ref)
            if not target_table and len(referenced_tables) == 1:
                target_table = referenced_tables[0]
            if target_table and cname in table_columns.get(target_table, set()):
                candidate_filter_cols.append((target_table, cname))

    seen_idx_suggestions: Set[tuple[str, str]] = set()
    for tname, cname in candidate_filter_cols:
        if cname not in indexed_columns.get(tname, set()) and (tname, cname) not in seen_idx_suggestions:
            seen_idx_suggestions.add((tname, cname))
            idx_name = f"idx_{tname}_{cname}"
            suggested_indexes.append(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {tname} ({cname});")
            issues.append(f"Column '{tname}.{cname}' is used in WHERE filtering without an index.")
            suggestions.append(f"Add index '{idx_name}' on {tname}({cname}) to turn full table SCAN into index SEARCH.")

    # 4. Evaluate actual EXPLAIN QUERY PLAN findings
    has_where = ast.find(exp.Where) is not None
    for scan_detail in full_scans:
        match = re.search(r"SCAN\s+([^\s]+)", scan_detail, re.IGNORECASE)
        scanned_tbl = match.group(1) if match else "table"
        if has_where:
            issues.append(f"Execution plan performs a full table scan ({scan_detail}) despite filtering conditions.")
        else:
            issues.append(f"Execution plan performs a full table scan ({scan_detail}) because all rows are read.")

    for tb in temp_btrees:
        issues.append(f"Execution plan allocates a temporary B-Tree ({tb}) for sorting or grouping.")
        suggestions.append("Consider indexing the ORDER BY or GROUP BY columns to avoid temporary B-Tree sorting.")

    # Only report as well-indexed/optimized if the actual plan confirms no unindexed filtered scans or temp B-trees
    if not issues and index_searches and not temp_btrees:
        assessment = "The execution plan uses index-backed SEARCH operations with no temporary B-Tree sorting."
        is_optimized = True
    elif not issues and not full_scans and not temp_btrees:
        assessment = "The execution plan shows no detected inefficiencies."
        is_optimized = True
    else:
        assessment = (
            "The execution plan shows potential optimization opportunities "
            "(full table scans, temporary B-Tree sorting, or unindexed filters)."
        )
        is_optimized = False

    explain_guide = (
        "EXPLAIN QUERY PLAN shows how SQLite executes a query without running it: "
        "'SCAN' means reading every row in a table, 'SEARCH ... USING INDEX' means fast B-Tree lookup, "
        "and 'USE TEMP B-TREE' indicates an extra in-memory sort/group pass."
    )

    return {
        "sql": normalized_sql,
        "is_optimized": is_optimized,
        "assessment": assessment,
        "plan_steps": plan_steps,
        "summary": {
            "full_scans": len(full_scans),
            "index_searches": len(index_searches),
            "temp_btrees": len(temp_btrees),
        },
        "issues": issues,
        "suggestions": suggestions,
        "suggested_indexes": suggested_indexes,
        "explain_guide": explain_guide,
    }
