from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config.settings import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        logger.info("Database connection established successfully")
        yield db
    except Exception:
        logger.error("Database session failed", exc_info=True)
        raise
    finally:
        db.close()
        logger.info("Database session closed")
