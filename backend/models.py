from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base, HistoryBase


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False)
    phone = Column(String(30), nullable=True)
    city = Column(String(80), nullable=False, index=True)
    country = Column(String(80), nullable=False, default="India")
    segment = Column(String(50), nullable=False, default="Consumer")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    orders = relationship("Order", back_populates="customer")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False)
    role = Column(String(80), nullable=False)
    department = Column(String(80), nullable=False)
    region = Column(String(80), nullable=False)
    hire_date = Column(Date, nullable=False, default=date.today)
    salary = Column(Float, nullable=False)

    orders = relationship("Order", back_populates="employee")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    unit_price = Column(Float, nullable=False)
    stock_quantity = Column(Integer, nullable=False, default=0)
    sku = Column(String(50), unique=True, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    orders = relationship("Order", back_populates="product")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True, index=True)
    quantity = Column(Integer, nullable=False)
    total_amount = Column(Float, nullable=False)
    order_date = Column(DateTime, nullable=False, index=True)
    status = Column(String(40), nullable=False, default="Completed")

    customer = relationship("Customer", back_populates="orders")
    product = relationship("Product", back_populates="orders")
    employee = relationship("Employee", back_populates="orders")
    transactions = relationship("Transaction", back_populates="order")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    payment_method = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(40), nullable=False, index=True)
    transaction_date = Column(DateTime, nullable=False, index=True)
    failure_reason = Column(String(200), nullable=True)

    order = relationship("Order", back_populates="transactions")


class QueryHistory(HistoryBase):
    __tablename__ = "query_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(80), nullable=False, index=True)
    question = Column(Text, nullable=False)
    generated_sql = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)
    row_count = Column(Integer, nullable=False, default=0)
    execution_time_ms = Column(Float, nullable=True)
    suggested_chart = Column(String(30), nullable=True)
    status = Column(String(30), nullable=False, default="success")
    error_message = Column(Text, nullable=True)
    result_snapshot_json = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
