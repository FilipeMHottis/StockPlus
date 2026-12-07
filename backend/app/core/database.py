"""Configuração da engine SQLAlchemy 2.0, sessão e base declarativa."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# Engine com pool_pre_ping para detectar conexões caídas automaticamente
engine = create_engine(
    settings.sqlalchemy_database_uri if hasattr(settings, "sqlalchemy_database_uri") else settings.DATABASE_URL,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


class Base(DeclarativeBase):
    """Classe base de todos os modelos ORM SQLAlchemy do Stock Plus."""


def get_db() -> Generator[Session, None, None]:
    """Dependency reutilizável do FastAPI que fornece uma sessão por requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
