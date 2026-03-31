from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

# Using aiosqlite for async database operations
DATABASE_URL = "sqlite+aiosqlite:///./emails.db"

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    # Need to allow multiple threads to interact with sqlite
    connect_args={"check_same_thread": False}
)

# Enable WAL (Write-Ahead Logging) mode for SQLite to handle concurrent reads/writes
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.close()

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
