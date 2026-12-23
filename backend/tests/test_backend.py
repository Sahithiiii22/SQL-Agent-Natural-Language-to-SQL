import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402
from seed_data import init_db  # noqa: E402
from sql_validator import SQLValidationError, validate_sql  # noqa: E402
from query_executor import execute_safe_query  # noqa: E402
from query_optimizer import analyze_query_plan  # noqa: E402
from schema_inspector import get_database_schema  # noqa: E402
from conversation import ConversationTurn, conversation_memory  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    init_db()


client = TestClient(app)


def test_schema_inspector_has_five_tables():
    schema = get_database_schema()
    table_names = {t["name"] for t in schema["tables"]}
    assert table_names == {"customers", "employees", "products", "orders", "transactions"}
    for t in schema["tables"]:
        assert t["row_count"] > 0


def test_sql_validator_allows_safe_select_and_cte():
    sql, tables = validate_sql("SELECT name, city FROM customers WHERE city = 'Hyderabad'")
    assert "LIMIT" in sql.upper()
    assert tables == ["customers"]

    cte_sql, cte_tables = validate_sql(
        "WITH top_c AS (SELECT customer_id, SUM(total_amount) AS spend FROM orders GROUP BY customer_id) "
        "SELECT c.name, top_c.spend FROM top_c JOIN customers c ON c.id = top_c.customer_id ORDER BY spend DESC LIMIT 5"
    )
    assert "LIMIT 5" in cte_sql.upper()
    assert set(cte_tables) == {"orders", "customers"}


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE customers",
        "DELETE FROM orders WHERE id = 1",
        "UPDATE customers SET city = 'Mars'",
        "INSERT INTO customers (name, email, city) VALUES ('x', 'x@y.com', 'Hyd')",
        "ALTER TABLE customers ADD COLUMN foo TEXT",
        "PRAGMA table_info(customers)",
        "SELECT * FROM customers; DROP TABLE orders;",
        "SELECT * FROM nonexistent_table",
        "SELECT * FROM query_history",
    ],
)
def test_sql_validator_blocks_unsafe_or_unknown_queries(bad_sql):
    with pytest.raises(SQLValidationError):
        validate_sql(bad_sql)


def test_real_queries_from_prompt_examples():
    queries = [
        # Top 5 customers by total purchase amount
        """
        SELECT c.name, c.city, ROUND(SUM(o.total_amount), 2) AS total_purchase
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        GROUP BY c.id, c.name, c.city
        ORDER BY total_purchase DESC
        LIMIT 5
        """,
        # Total sales for each city
        """
        SELECT c.city, ROUND(SUM(o.total_amount), 2) AS total_sales
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        GROUP BY c.city
        ORDER BY total_sales DESC
        """,
        # Products with highest sales
        """
        SELECT p.name, p.category, ROUND(SUM(o.total_amount), 2) AS revenue
        FROM products p
        JOIN orders o ON p.id = o.product_id
        GROUP BY p.id, p.name, p.category
        ORDER BY revenue DESC
        """,
        # Customers who have never placed an order
        """
        SELECT c.id, c.name, c.city
        FROM customers c
        LEFT JOIN orders o ON c.id = o.customer_id
        WHERE o.id IS NULL
        """,
        # Monthly revenue for 2025
        """
        SELECT strftime('%Y-%m', order_date) AS month, ROUND(SUM(total_amount), 2) AS revenue
        FROM orders
        WHERE strftime('%Y', order_date) = '2025'
        GROUP BY month
        ORDER BY month ASC
        """,
        # Compare completed and failed transactions
        """
        SELECT status, COUNT(*) AS tx_count, ROUND(SUM(amount), 2) AS total_amount
        FROM transactions
        WHERE status IN ('Completed', 'Failed')
        GROUP BY status
        """,
    ]

    for q in queries:
        res = execute_safe_query(q)
        assert res["row_count"] > 0
        assert len(res["columns"]) >= 2


def test_query_optimizer_detects_select_star_and_unindexed_filter():
    plan = analyze_query_plan("SELECT * FROM orders WHERE status = 'Completed' ORDER BY total_amount DESC")
    assert plan["is_optimized"] is False
    assert any("SELECT *" in issue for issue in plan["issues"])
    assert any("orders" in idx for idx in plan["suggested_indexes"])
    assert len(plan["plan_steps"]) > 0


def test_conversation_memory_roundtrip():
    sid = "pytest-session"
    conversation_memory.reset_session(sid)
    conversation_memory.add_turn(
        sid,
        ConversationTurn(
            question="Show all customers from Hyderabad",
            sql="SELECT id, name, city FROM customers WHERE city = 'Hyderabad'",
            explanation="Lists Hyderabad customers",
            columns=["id", "name", "city"],
            row_count=4,
        ),
    )
    ctx = conversation_memory.format_context_for_prompt(sid)
    assert "Hyderabad" in ctx
    conversation_memory.reset_session(sid)
    assert "No prior conversation context" in conversation_memory.format_context_for_prompt(sid)


def test_api_endpoints_end_to_end():
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_schema = client.get("/api/schema")
    assert r_schema.status_code == 200
    assert len(r_schema.json()["tables"]) == 5

    r_stats = client.get("/api/dashboard-stats")
    assert r_stats.status_code == 200
    stats = r_stats.json()
    assert stats["total_customers"] >= 20
    assert stats["total_orders"] > 50
    assert stats["total_revenue"] > 0
    assert len(stats["monthly_revenue_2025"]) == 12

    r_exec = client.post(
        "/api/execute-sql",
        json={"sql": "SELECT city, COUNT(*) AS customer_count FROM customers GROUP BY city ORDER BY customer_count DESC"},
    )
    assert r_exec.status_code == 200
    data = r_exec.json()
    assert data["row_count"] > 0
    assert "optimization" in data
    assert "explanation_details" in data

    r_bad = client.post("/api/execute-sql", json={"sql": "DROP TABLE customers"})
    assert r_bad.status_code == 400

    r_opt = client.post("/api/optimize", json={"sql": "SELECT name FROM customers WHERE email = 'aarav.sharma@techcorp.in'"})
    assert r_opt.status_code == 200
    assert "plan_steps" in r_opt.json()

    r_hist = client.get("/api/history")
    assert r_hist.status_code == 200

    r_reset = client.post("/api/conversation/reset", json={"session_id": "test-123"})
    assert r_reset.status_code == 200
