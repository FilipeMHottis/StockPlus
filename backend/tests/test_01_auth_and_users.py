"""Testes de saúde da API, autenticação JWT, usuários e controle de acesso (RBAC).

Cobre caminhos de sucesso e cenários de erro (401, 403, 404, 409, 422, 503).
"""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db
from app.main import app
from tests.conftest import login_headers


def test_healthcheck_ok_and_db_failure_returns_503(client: TestClient) -> None:
    """Valida `/health` saudável (200) e erro controlado (503) se o banco falhar."""
    ok_resp = client.get("/health")
    assert ok_resp.status_code == 200
    assert ok_resp.json() == {"status": "ok", "database": "ok"}

    # Simula falha de conexão no PostgreSQL usando uma sessão quebrada temporária
    class _BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError("Conexão recusada simulada")

    def _broken_get_db():
        yield _BrokenSession()

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = _broken_get_db
    try:
        fail_resp = client.get("/health")
        assert fail_resp.status_code == 503
        assert "indisponível" in fail_resp.json()["detail"].lower()
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_db] = previous_override


def test_login_errors_and_invalid_tokens(client: TestClient) -> None:
    """Garante rejeição (401) para credenciais incorretas, ausentes ou tokens inválidos."""
    # Usuário inexistente
    resp_unknown = client.post(
        "/api/v1/auth/login",
        data={"username": "nao.existe", "password": "123"},
    )
    assert resp_unknown.status_code == 401

    # Senha errada
    resp_wrong_pw = client.post(
        "/api/v1/auth/login",
        data={"username": "admin.teste", "password": "senha_errada"},
    )
    assert resp_wrong_pw.status_code == 401

    # Acesso sem token
    assert client.get("/api/v1/auth/me").status_code == 401

    # Token JWT inválido/adulterado
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer token.invalido.aqui"},
        ).status_code
        == 401
    )

    # Token válido retorna o usuário autenticado
    headers = login_headers(client, "caixa.teste")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "caixa.teste"
    assert me.json()["role"] == "OPERATOR"
    assert "password_hash" not in me.json()


def test_user_management_rbac_validation_and_deactivation(client: TestClient) -> None:
    """Testa CRUD de usuários, bloqueio por papel, conflito de username e login após inativar."""
    op_headers = login_headers(client, "caixa.teste")
    mgr_headers = login_headers(client, "gerente.teste")
    admin_headers = login_headers(client, "admin.teste")

    # Operador e Gerente não podem listar nem criar usuários (apenas ADMIN)
    assert client.get("/api/v1/users", headers=op_headers).status_code == 403
    assert client.get("/api/v1/users", headers=mgr_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            headers=mgr_headers,
            json={"name": "X", "username": "xuser", "password": "password123"},
        ).status_code
        == 403
    )

    # Senha curta (< 6 caracteres) deve ser rejeitada pelo Pydantic (422)
    short_pw = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={"name": "Curta", "username": "curta", "password": "123"},
    )
    assert short_pw.status_code == 422

    # Username duplicado deve retornar 409 Conflict
    dup_user = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={"name": "Dup", "username": "caixa.teste", "password": "password123"},
    )
    assert dup_user.status_code == 409

    # Criação válida + atualização de senha + login com senha nova
    created = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "name": "Novo Operador",
            "username": "novo.op",
            "password": "senha_inicial",
            "role": "OPERATOR",
        },
    )
    assert created.status_code == 201
    new_user_id = created.json()["id"]

    # Atualiza senha
    patched = client.patch(
        f"/api/v1/users/{new_user_id}",
        headers=admin_headers,
        json={"password": "nova_senha_999"},
    )
    assert patched.status_code == 200

    # Senha antiga falha, senha nova funciona
    assert (
        client.post(
            "/api/v1/auth/login",
            data={"username": "novo.op", "password": "senha_inicial"},
        ).status_code
        == 401
    )
    new_token_headers = login_headers(client, "novo.op", "nova_senha_999")

    # Soft delete (inativação) bloqueia imediatamente o token antigo e novos logins
    deactivated = client.delete(f"/api/v1/users/{new_user_id}", headers=admin_headers)
    assert deactivated.status_code == 200
    assert deactivated.json()["active"] is False

    assert client.get("/api/v1/auth/me", headers=new_token_headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            data={"username": "novo.op", "password": "nova_senha_999"},
        ).status_code
        == 401
    )

    # Usuário inexistente retorna 404
    assert (
        client.patch(
            f"/api/v1/users/{uuid4()}",
            headers=admin_headers,
            json={"name": "Fantasma"},
        ).status_code
        == 404
    )
