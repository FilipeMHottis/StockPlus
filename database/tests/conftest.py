"""Configuração e fixtures compartilhadas para os testes do banco Stock Plus.

Este módulo conecta-se exclusivamente ao banco de TESTE definido em `.env.test`
na raiz do repositório (por padrão na porta 5433, banco `stockplus_test`),
garantindo que os testes nunca alterem o banco principal.

Cada função de teste recebe uma conexão isolada dentro de uma transação que
sofre ROLLBACK ao final, mantendo os dados fictícios originais intactos.
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

import pg8000.dbapi
import pytest
from dotenv import dotenv_values

# Caminho raiz do projeto (dois níveis acima de database/tests/conftest.py)
ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_TEST_PATH = ROOT_DIR / ".env.test"


def load_test_db_config() -> dict[str, Any]:
    """Lê as credenciais de conexão a partir do arquivo `.env.test`."""
    env = dotenv_values(ENV_TEST_PATH)
    return {
        "host": env.get("POSTGRES_HOST", "127.0.0.1"),
        "port": int(env.get("POSTGRES_TEST_PORT") or env.get("POSTGRES_PORT") or 5433),
        "database": env.get("POSTGRES_DB", "stockplus_test"),
        "user": env.get("POSTGRES_USER", "stockplus_test"),
        "password": env.get("POSTGRES_PASSWORD", "stockplus_test_password"),
    }


@pytest.fixture(scope="session")
def db_config() -> dict[str, Any]:
    """Disponibiliza a configuração do banco de teste para a sessão do pytest."""
    return load_test_db_config()


@pytest.fixture()
def db_conn(db_config: dict[str, Any]) -> Generator[pg8000.dbapi.Connection, None, None]:
    """Abre uma conexão isolada por teste com ROLLBACK automático ao final.

    Dessa forma, inserções, atualizações e testes de erro feitos em um teste
    não vazam para o próximo nem corrompem os dados iniciais de `test_data.sql`.
    """
    conn = pg8000.dbapi.connect(**db_config)
    # Desliga autocommit para controlar manualmente a transação de cada teste
    conn.autocommit = False
    try:
        yield conn
    finally:
        # Desfaz todas as alterações feitas durante o teste
        conn.rollback()
        conn.close()


@contextmanager
def db_savepoint(conn: pg8000.dbapi.Connection, name: str = "sp_test") -> Generator[None, None, None]:
    """Cria um SAVEPOINT temporário para testar comandos que devem falhar.

    No PostgreSQL, qualquer erro SQL coloca a transação inteira em estado
    abortado até um ROLLBACK. Usando SAVEPOINT, conseguimos capturar a exceção
    esperada e restaurar a transação para continuar o mesmo teste.
    """
    cur = conn.cursor()
    cur.execute(f"SAVEPOINT {name}")
    try:
        yield
    except Exception:
        cur.execute(f"ROLLBACK TO SAVEPOINT {name}")
        raise
    else:
        cur.execute(f"RELEASE SAVEPOINT {name}")
    finally:
        cur.close()


def assert_raises_db_error(
    conn: pg8000.dbapi.Connection,
    sql: str,
    params: tuple[Any, ...] | None = None,
    expected_sqlstate: str | None = None,
) -> Exception:
    """Executa uma query que deve ser rejeitada pelo PostgreSQL e retorna o erro.

    Args:
        conn: Conexão ativa do teste.
        sql: Comando SQL que deve violar uma constraint, índice ou trigger.
        params: Parâmetros posicionais do comando SQL.
        expected_sqlstate: Código SQLSTATE opcional (ex.: '23505' unique,
            '23514' check, 'P0001' raise_exception de trigger).
    """
    with pytest.raises(pg8000.dbapi.DatabaseError) as exc_info:
        with db_savepoint(conn):
            cur = conn.cursor()
            try:
                cur.execute(sql, params or ())
            finally:
                cur.close()

    if expected_sqlstate is not None:
        # pg8000 expõe os detalhes do erro no dicionário em exc.args[0]
        err_payload = exc_info.value.args[0] if exc_info.value.args else {}
        if isinstance(err_payload, dict):
            assert err_payload.get("C") == expected_sqlstate, (
                f"SQLSTATE esperado '{expected_sqlstate}', obtido '{err_payload.get('C')}': "
                f"{err_payload.get('M')}"
            )

    return exc_info.value
