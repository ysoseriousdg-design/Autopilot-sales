"""
Core database models and session management.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer, DateTime, func, Text, JSON
from datetime import datetime
from typing import Optional


class Base(DeclarativeBase):
    pass


# Database session factory - initialized lazily
engine = None
async_session_maker = None


async def init_db(database_url: str):
    """Initialize database engine and session factory."""
    global engine, async_session_maker
    engine = create_async_engine(database_url, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """Get a database session."""
    if async_session_maker is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    async with async_session_maker() as session:
        yield session


async def close_db():
    """Close the database connection."""
    global engine
    if engine:
        await engine.dispose()