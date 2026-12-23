from datetime import datetime, date, timedelta
import random
from sqlalchemy.orm import Session

from database import Base, HistoryBase, engine, history_engine, SessionLocal
from models import Customer, Employee, Order, Product, Transaction


def init_db() -> None:
    """Create database tables and seed sample data if the database is empty."""
    Base.metadata.create_all(bind=engine)
    HistoryBase.metadata.create_all(bind=history_engine)

    db = SessionLocal()
    try:
        if db.query(Customer).count() > 0:
            return
        _seed_sample_data(db)
    finally:
        db.close()


def _seed_sample_data(db: Session) -> None:
    rng = random.Random(42)

    customers_data = [
        ("Aarav Sharma", "aarav.sharma@techcorp.in", "+91-9849011001", "Hyderabad", "India", "Enterprise", datetime(2024, 1, 15)),
        ("Priya Reddy", "priya.reddy@hydfintech.in", "+91-9849011002", "Hyderabad", "India", "Enterprise", datetime(2024, 2, 10)),
        ("Rohan Verma", "rohan.verma@vermasystems.in", "+91-9849011003", "Bengaluru", "India", "SMB", datetime(2024, 3, 5)),
        ("Ananya Iyer", "ananya.iyer@cloudpeak.in", "+91-9849011004", "Bengaluru", "India", "Enterprise", datetime(2024, 3, 22)),
        ("Vikram Patel", "vikram.patel@patelretail.in", "+91-9849011005", "Mumbai", "India", "SMB", datetime(2024, 4, 12)),
        ("Sneha Kulkarni", "sneha.k@finbridge.in", "+91-9849011006", "Mumbai", "India", "Enterprise", datetime(2024, 5, 1)),
        ("Karthik Nair", "karthik.nair@nairlogistics.in", "+91-9849011007", "Chennai", "India", "SMB", datetime(2024, 5, 18)),
        ("Meera Krishnan", "meera.k@southware.in", "+91-9849011008", "Chennai", "India", "Consumer", datetime(2024, 6, 9)),
        ("Arjun Mehta", "arjun.mehta@delhidigital.in", "+91-9849011009", "Delhi", "India", "Enterprise", datetime(2024, 7, 14)),
        ("Neha Gupta", "neha.gupta@guptamedia.in", "+91-9849011010", "Delhi", "India", "SMB", datetime(2024, 8, 2)),
        ("Siddharth Rao", "siddharth.rao@deccanai.in", "+91-9849011011", "Hyderabad", "India", "Enterprise", datetime(2024, 8, 25)),
        ("Divya Joshi", "divya.joshi@puneanalytics.in", "+91-9849011012", "Pune", "India", "SMB", datetime(2024, 9, 10)),
        ("Rahul Deshmukh", "rahul.d@sahayadri.in", "+91-9849011013", "Pune", "India", "Consumer", datetime(2024, 10, 4)),
        ("Pooja Menon", "pooja.menon@malabartech.in", "+91-9849011014", "Bengaluru", "India", "Enterprise", datetime(2024, 11, 1)),
        ("Aditya Singh", "aditya.singh@northstar.in", "+91-9849011015", "Delhi", "India", "Consumer", datetime(2024, 11, 20)),
        ("Kavya Varma", "kavya.varma@hyderabadlabs.in", "+91-9849011016", "Hyderabad", "India", "SMB", datetime(2024, 12, 8)),
        ("Nikhil Bansal", "nikhil.bansal@bansalventures.in", "+91-9849011017", "Mumbai", "India", "Consumer", datetime(2025, 1, 11)),
        # Customers who have never placed an order (for LEFT JOIN / subquery demos)
        ("Tanvi Kapoor", "tanvi.kapoor@kapoorstudios.in", "+91-9849011018", "Delhi", "India", "Consumer", datetime(2025, 2, 14)),
        ("Harsha Vardhan", "harsha.v@hydinnovate.in", "+91-9849011019", "Hyderabad", "India", "SMB", datetime(2025, 3, 21)),
        ("Ishita Chatterjee", "ishita.c@bengaldata.in", "+91-9849011020", "Kolkata", "India", "Consumer", datetime(2025, 4, 30)),
        ("Varun Malhotra", "varun.m@malhotragroup.in", "+91-9849011021", "Pune", "India", "SMB", datetime(2025, 6, 15)),
    ]

    customers = [
        Customer(
            name=n, email=e, phone=p, city=c, country=co, segment=seg, created_at=dt
        )
        for n, e, p, c, co, seg, dt in customers_data
    ]
    db.add_all(customers)
    db.flush()

    employees_data = [
        ("Rakesh Kumar", "rakesh.kumar@company.in", "Sales Director", "Enterprise Sales", "South", date(2021, 3, 15), 145000.0),
        ("Deepika Nair", "deepika.nair@company.in", "Account Manager", "Enterprise Sales", "South", date(2022, 6, 1), 98000.0),
        ("Manish Tiwari", "manish.tiwari@company.in", "Senior Sales", "Sales", "West", date(2022, 1, 10), 92000.0),
        ("Swati Kulkarni", "swati.kulkarni@company.in", "Sales Representative", "Sales", "West", date(2023, 4, 20), 68000.0),
        ("Gaurav Saxena", "gaurav.saxena@company.in", "Account Manager", "Enterprise Sales", "North", date(2021, 11, 5), 105000.0),
        ("Shruti Bose", "shruti.bose@company.in", "Sales Representative", "Customer Success", "East", date(2023, 8, 12), 64000.0),
        ("Pranav Hegde", "pranav.hegde@company.in", "Senior Sales", "Sales", "South", date(2022, 9, 18), 89000.0),
        ("Nandini Rao", "nandini.rao@company.in", "Customer Success Lead", "Customer Success", "South", date(2021, 7, 22), 110000.0),
    ]
    employees = [
        Employee(
            name=n, email=e, role=r, department=d, region=reg, hire_date=hd, salary=sal
        )
        for n, e, r, d, reg, hd, sal in employees_data
    ]
    db.add_all(employees)
    db.flush()

    products_data = [
        ("CloudAnalytics Pro License", "Software", 1200.0, 250, "SW-CA-001", True),
        ("Enterprise Data Warehouse", "Cloud Services", 3500.0, 100, "CS-DW-002", True),
        ("AI Query Engine Add-on", "Software", 850.0, 180, "SW-AQ-003", True),
        ("Edge Gateway Router X1", "Hardware", 620.0, 75, "HW-EG-004", True),
        ("NVMe Storage Array 4TB", "Hardware", 1450.0, 40, "HW-ST-005", True),
        ("24/7 Priority Support Plan", "Support", 500.0, 500, "SP-PR-006", True),
        ("Managed Kubernetes Cluster", "Cloud Services", 2200.0, 120, "CS-MK-007", True),
        ("USB-C Docking Station Pro", "Accessories", 180.0, 320, "AC-DS-008", True),
        ("Biometric Security Key", "Accessories", 95.0, 450, "AC-BK-009", True),
        ("Security Audit & Compliance Pack", "Support", 1600.0, 90, "SP-SA-010", True),
        ("Legacy On-Prem Connector", "Software", 400.0, 15, "SW-LC-011", False),
    ]
    products = [
        Product(
            name=n, category=cat, unit_price=up, stock_quantity=sq, sku=sku, is_active=act
        )
        for n, cat, up, sq, sku, act in products_data
    ]
    db.add_all(products)
    db.flush()

    # Only first 17 customers place orders; last 4 have never placed an order
    active_customers = customers[:17]
    payment_methods = ["Credit Card", "UPI", "Bank Transfer", "Net Banking", "Debit Card"]
    failure_reasons = [
        "Insufficient funds",
        "Bank gateway timeout",
        "Card expired",
        "Daily transaction limit exceeded",
    ]

    orders = []
    # Create steady monthly orders across all 12 months of 2025 + some in 2024 and 2026
    date_buckets = []
    for month in range(1, 13):
        # 5 to 8 orders per month in 2025 for rich monthly revenue charts
        count = rng.randint(5, 8)
        for _ in range(count):
            day = rng.randint(1, 28)
            date_buckets.append(datetime(2025, month, day, rng.randint(9, 19), rng.randint(0, 59)))

    # Add 12 orders in late 2024 and 8 orders in early 2026
    for _ in range(12):
        m = rng.randint(9, 12)
        d = rng.randint(1, 28)
        date_buckets.append(datetime(2024, m, d, rng.randint(9, 19), rng.randint(0, 59)))
    for _ in range(8):
        m = rng.randint(1, 4)
        d = rng.randint(1, 28)
        date_buckets.append(datetime(2026, m, d, rng.randint(9, 19), rng.randint(0, 59)))

    date_buckets.sort()

    for idx, order_dt in enumerate(date_buckets):
        # Weight top customers slightly higher so top 5 leaderboard is clear
        if idx % 5 == 0:
            cust = rng.choice(active_customers[:5])
        else:
            cust = rng.choice(active_customers)

        prod = rng.choice(products[:10])
        emp = rng.choice(employees)
        qty = rng.randint(1, 5)
        total = round(prod.unit_price * qty, 2)

        roll = rng.random()
        if roll < 0.78:
            o_status = "Completed"
        elif roll < 0.90:
            o_status = "Shipped"
        elif roll < 0.95:
            o_status = "Processing"
        else:
            o_status = "Cancelled"

        order = Order(
            customer_id=cust.id,
            product_id=prod.id,
            employee_id=emp.id,
            quantity=qty,
            total_amount=total,
            order_date=order_dt,
            status=o_status,
        )
        orders.append(order)

    db.add_all(orders)
    db.flush()

    transactions = []
    for order in orders:
        tx_dt = order.order_date + timedelta(minutes=rng.randint(2, 45))
        method = rng.choice(payment_methods)
        if order.status == "Cancelled":
            # Cancelled orders either have a Failed or Refunded transaction
            if rng.random() < 0.65:
                t_status = "Failed"
                reason = rng.choice(failure_reasons)
            else:
                t_status = "Refunded"
                reason = "Order cancelled by customer"
        elif order.status == "Processing":
            t_status = "Pending" if rng.random() < 0.5 else "Completed"
            reason = None
        else:
            # Occasionally a first attempt failed before a completed retry
            if rng.random() < 0.14:
                transactions.append(
                    Transaction(
                        order_id=order.id,
                        payment_method=method,
                        amount=order.total_amount,
                        status="Failed",
                        transaction_date=tx_dt,
                        failure_reason=rng.choice(failure_reasons),
                    )
                )
                tx_dt = tx_dt + timedelta(minutes=rng.randint(5, 20))
                method = rng.choice(payment_methods)
            t_status = "Completed"
            reason = None

        transactions.append(
            Transaction(
                order_id=order.id,
                payment_method=method,
                amount=order.total_amount,
                status=t_status,
                transaction_date=tx_dt,
                failure_reason=reason,
            )
        )

    db.add_all(transactions)
    db.commit()
