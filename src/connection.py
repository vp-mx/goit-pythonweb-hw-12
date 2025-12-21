"""Database connection and session management."""
from typing import Generator

from sqlalchemy.engine import create_engine
from sqlalchemy.orm import sessionmaker, Session as SQLSession

from src.settings import settings


engine = create_engine(settings.database_url, echo=settings.database_echo)
Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[SQLSession, None, None]:
    """Database session dependency for FastAPI routes.

    :return: Database session.
    """
    db = Session()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
