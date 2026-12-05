"""SQLAlchemy engine, session factory, and Base ORM declaration."""

from __future__ import annotations

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base class for all RetainAI ORM models."""


def create_db_engine(database_url: str):
    """Create SQLAlchemy engine configured cleanly for PostgreSQL or SQLite."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    """Create a session factory bound to the configured database URL."""
    engine = create_db_engine(database_url)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_dependency(session_factory: sessionmaker[Session]):
    """Yield a transactional database session per request."""

    def _get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    return _get_db
