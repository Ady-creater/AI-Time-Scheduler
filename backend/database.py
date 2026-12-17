"""PostgreSQL database connection and session management."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from config import settings

DATABASE_URL = settings.database_url

engine_kwargs: dict = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create database tables if they do not exist."""
    import models  # noqa: F401 - ensure models are registered on Base.metadata

    Base.metadata.create_all(bind=engine)



def init_db() -> None:
    """Create database tables if they do not exist."""
    import models  # noqa: F401 - ensure models are registered on Base.metadata

    Base.metadata.create_all(bind=engine)