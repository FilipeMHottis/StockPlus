"""Fixtures de teste para a API FastAPI conectadas ao banco de teste (`.env.test`).

Usa `join_transaction_mode="create_savepoint"` do SQLAlchemy 2.0 para que cada
teste rode em uma transação isolada com ROLLBACK ao final, mesmo quando os
endpoints chamam `db.commit()`.
"""

from pathlib import Path
from typing import Generator

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models.stock_and_admin import User

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_TEST_PATH = ROOT_DIR / ".env.test"


def _build_test_db_url() -> str:
    env = dotenv_values(ENV_TEST_PATH)
    host = env.get("POSTGRES_HOST", "127.0.0.1")
    port = env.get("POSTGRES_TEST_PORT") or env.get("POSTGRES_PORT") or "5433"
    db_name = env.get("POSTGRES_DB", "stockplus_test")
    user = env.get("POSTGRES_USER", "stockplus_test")
    password = env.get("POSTGRES_PASSWORD", "stockplus_test_password")
    return f"postgresql+pg8000://{user}:{password}@{host}:{port}/{db_name}"


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(_build_test_db_url(), pool_pre_ping=True, future=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    """Sessão isolada por teste que desfaz todos os commits ao final."""
    connection = test_engine.connect()
    outer_tx = connection.begin()
    session = Session(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    # Atualiza os hashes fictícios dos usuários de teste para hashes Argon2id reais
    # apenas dentro desta transação isolada, permitindo login real nos testes.
    test_password_hash = hash_password("teste123")
    for username in ("admin.teste", "gerente.teste", "caixa.teste"):
        user = session.scalar(select(User).where(User.username == username))
        if user is not None:
            user.password_hash = test_password_hash
    session.flush()

    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """TestClient FastAPI com `get_db` sobrescrito pela sessão isolada."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def login_headers(client: TestClient, username: str, password: str = "teste123") -> dict[str, str]:
    """Helper reutilizável para autenticar e retornar o header `Authorization`."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
