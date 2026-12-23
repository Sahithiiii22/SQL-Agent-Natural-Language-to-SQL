from typing import Any, Dict, List
from sqlalchemy import inspect, text

from database import engine

ALLOWED_TABLES = {"customers", "employees", "products", "orders", "transactions"}


def get_database_schema() -> Dict[str, Any]:
    """Inspect the SQLite database and return structured schema metadata."""
    inspector = inspect(engine)
    table_names = [t for t in inspector.get_table_names() if t in ALLOWED_TABLES]

    tables: List[Dict[str, Any]] = []
    relationships: List[Dict[str, str]] = []

    with engine.connect() as conn:
        for table_name in sorted(table_names):
            pk_info = inspector.get_pk_constraint(table_name)
            pk_cols = set(pk_info.get("constrained_columns", []))

            fk_list = inspector.get_foreign_keys(table_name)
            fk_map: Dict[str, str] = {}
            for fk in fk_list:
                ref_table = fk.get("referred_table")
                ref_cols = fk.get("referred_columns", [])
                for idx, col in enumerate(fk.get("constrained_columns", [])):
                    ref_col = ref_cols[idx] if idx < len(ref_cols) else "id"
                    fk_map[col] = f"{ref_table}.{ref_col}"
                    relationships.append(
                        {
                            "from_table": table_name,
                            "from_column": col,
                            "to_table": ref_table,
                            "to_column": ref_col,
                        }
                    )

            indexes = inspector.get_indexes(table_name)
            indexed_cols = set()
            for idx in indexes:
                for col in idx.get("column_names", []):
                    indexed_cols.add(col)

            columns = []
            for col in inspector.get_columns(table_name):
                col_name = col["name"]
                columns.append(
                    {
                        "name": col_name,
                        "type": str(col["type"]),
                        "nullable": bool(col.get("nullable", True)),
                        "primary_key": col_name in pk_cols,
                        "foreign_key": fk_map.get(col_name),
                        "indexed": col_name in indexed_cols or col_name in pk_cols,
                    }
                )

            row_count = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar() or 0
            tables.append(
                {
                    "name": table_name,
                    "row_count": int(row_count),
                    "columns": columns,
                }
            )

    return {
        "dialect": "sqlite",
        "tables": tables,
        "relationships": relationships,
    }


def format_schema_for_llm() -> str:
    """Format the database schema as concise DDL-like text for LLM prompts."""
    schema = get_database_schema()
    lines: List[str] = ["Database Dialect: SQLite", "Tables:"]

    for table in schema["tables"]:
        lines.append(f"\nTable: {table['name']} ({table['row_count']} rows)")
        for col in table["columns"]:
            flags = []
            if col["primary_key"]:
                flags.append("PK")
            if col["foreign_key"]:
                flags.append(f"FK -> {col['foreign_key']}")
            if not col["nullable"]:
                flags.append("NOT NULL")
            flag_str = f" [{', '.join(flags)}]" if flags else ""
            lines.append(f"  - {col['name']} ({col['type']}){flag_str}")

    if schema["relationships"]:
        lines.append("\nRelationships:")
        for rel in schema["relationships"]:
            lines.append(
                f"  - {rel['from_table']}.{rel['from_column']} = {rel['to_table']}.{rel['to_column']}"
            )

    return "\n".join(lines)
