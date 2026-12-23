import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DEFAULT_DB_PATH = BASE_DIR / "sql_agent.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

HISTORY_DB_PATH = BASE_DIR / "history.db"
HISTORY_DATABASE_URL = f"sqlite:///{HISTORY_DB_PATH.as_posix()}"


def _configure_sqlite_pragma(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
if DATABASE_URL.startswith("sqlite"):
    event.listen(engine, "connect", _configure_sqlite_pragma)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Separate database for query history so the business database stays purely read-only during query execution
history_engine = create_engine(
    HISTORY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
HistorySessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=history_engine)
HistoryBase = declarative_base()


def get_sqlite_db_path() -> Path:
    """Resolve the filesystem path for the SQLite business database."""
    if DATABASE_URL.startswith("sqlite:///"):
        raw_path = DATABASE_URL.replace("sqlite:///", "", 1)
        p = Path(raw_path)
        if not p.is_absolute():
            p = BASE_DIR / p
        return p
    return DEFAULT_DB_PATH


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_history_db():
    db = HistorySessionLocal()
    try:
        yield db
    finally:
        db.close()
