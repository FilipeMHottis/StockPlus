"""Testes de movimentação manual de estoque e regras de saldo negativo."""

from uuid import uuid4

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def test_stock_movements_entry_exit_and_errors(client: TestClient) -> None:
    """Valida entradas, saídas, bloqueio de estoque negativo, permissões e filtros."""
    op_headers = login_headers(client, "caixa.teste")
    mgr_headers = login_headers(client, "gerente.teste")
    admin_headers = login_headers(client, "admin.teste")

    # Carrega produto e motivos de estoque
    products = {
        p["name"]: p for p in client.get("/api/v1/products", headers=op_headers).json()["items"]
    }
    limao = products["Limão Zero"]
    initial_stock = limao["stock_quantity"]

    reasons = {
        r["name"]: r
        for r in client.get("/api/v1/stock-movement-reasons", headers=op_headers).json()["items"]
    }
    production = reasons["Production"]
    loss = reasons["Loss"]

    # Operador não pode lançar movimento manual de estoque (403)
    assert (
        client.post(
            "/api/v1/stock/movements",
            headers=op_headers,
            json={
                "product_id": limao["id"],
                "stock_movement_reason_id": production["id"],
                "quantity": 10,
            },
        ).status_code
        == 403
    )

    # Quantidade <= 0 falha no Pydantic (422); produto ou motivo inexistente retorna 404
    assert (
        client.post(
            "/api/v1/stock/movements",
            headers=mgr_headers,
            json={
                "product_id": limao["id"],
                "stock_movement_reason_id": production["id"],
                "quantity": 0,
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/stock/movements",
            headers=mgr_headers,
            json={
                "product_id": str(uuid4()),
                "stock_movement_reason_id": production["id"],
                "quantity": 5,
            },
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/stock/movements",
            headers=mgr_headers,
            json={
                "product_id": limao["id"],
                "stock_movement_reason_id": str(uuid4()),
                "quantity": 5,
            },
        ).status_code
        == 404
    )

    # Entrada de produção (+20)
    entry_resp = client.post(
        "/api/v1/stock/movements",
        headers=mgr_headers,
        json={
            "product_id": limao["id"],
            "stock_movement_reason_id": production["id"],
            "quantity": 20,
            "notes": "Lote extra de produção",
        },
    )
    assert entry_resp.status_code == 201

    after_entry = client.get(f"/api/v1/products/{limao['id']}", headers=op_headers).json()
    assert after_entry["stock_quantity"] == initial_stock + 20

    # Saída maior que o saldo disponível (allow_negative_stock=false) deve retornar 409 Conflict
    over_exit = client.post(
        "/api/v1/stock/movements",
        headers=mgr_headers,
        json={
            "product_id": limao["id"],
            "stock_movement_reason_id": loss["id"],
            "quantity": initial_stock + 999,
        },
    )
    assert over_exit.status_code == 409

    # Habilita `sales.allow_negative_stock = true` em Settings e confirma que agora permite
    settings_list = client.get("/api/v1/settings?q=allow_negative_stock", headers=admin_headers).json()["items"]
    allow_neg_id = settings_list[0]["id"]
    assert (
        client.patch(
            f"/api/v1/settings/{allow_neg_id}",
            headers=admin_headers,
            json={"value": "true"},
        ).status_code
        == 200
    )

    allowed_exit = client.post(
        "/api/v1/stock/movements",
        headers=mgr_headers,
        json={
            "product_id": limao["id"],
            "stock_movement_reason_id": loss["id"],
            "quantity": initial_stock + 25,
            "notes": "Perda permitida com saldo negativo",
        },
    )
    assert allowed_exit.status_code == 201
    after_neg = client.get(f"/api/v1/products/{limao['id']}", headers=op_headers).json()
    assert after_neg["stock_quantity"] == -5
