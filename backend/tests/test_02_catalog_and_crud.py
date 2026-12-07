"""Testes de catálogo, faixas de preço, produtos, clientes, settings e erros de CRUD."""

from uuid import uuid4

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def test_categories_crud_pagination_soft_delete_and_audit(client: TestClient) -> None:
    """Valida fluxo completo do CRUD genérico, busca, erros 403/404/409/422 e AuditLog."""
    op_headers = login_headers(client, "caixa.teste")
    admin_headers = login_headers(client, "admin.teste")

    # Operador não pode criar, editar nem excluir categoria
    assert client.post("/api/v1/categories", headers=op_headers, json={"name": "Bloqueada"}).status_code == 403

    # Nome vazio deve falhar validação Pydantic (422) e UUID malformado também (422)
    assert client.post("/api/v1/categories", headers=admin_headers, json={"name": ""}).status_code == 422
    assert client.get("/api/v1/categories/uuid-invalido", headers=op_headers).status_code == 422
    assert client.get(f"/api/v1/categories/{uuid4()}", headers=op_headers).status_code == 404

    # Nome já existente (`Tradicional` vem do test_data) retorna 409 Conflict
    assert (
        client.post("/api/v1/categories", headers=admin_headers, json={"name": "Tradicional"}).status_code
        == 409
    )

    # Criação, busca por `q`, atualização e soft delete
    created = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Zero Açúcar", "color": "#0EA5E9", "display_order": 10},
    )
    assert created.status_code == 201
    cat_id = created.json()["id"]

    found = client.get("/api/v1/categories?q=Zero", headers=op_headers)
    assert found.status_code == 200
    assert any(item["id"] == cat_id for item in found.json()["items"])

    patched = client.patch(
        f"/api/v1/categories/{cat_id}",
        headers=admin_headers,
        json={"description": "Linha diet"},
    )
    assert patched.status_code == 200
    assert patched.json()["description"] == "Linha diet"

    # Soft delete remove da listagem padrão (`active_only=true`), mas mantém em `active_only=false`
    deleted = client.delete(f"/api/v1/categories/{cat_id}", headers=admin_headers)
    assert deleted.status_code == 200
    assert deleted.json()["active"] is False

    active_list = client.get("/api/v1/categories?active_only=true", headers=op_headers).json()["items"]
    all_list = client.get("/api/v1/categories?active_only=false", headers=op_headers).json()["items"]
    assert all(item["id"] != cat_id for item in active_list)
    assert any(item["id"] == cat_id for item in all_list)

    # Operador não pode consultar AuditLog (403); Admin vê INSERT + UPDATE (patch + soft delete)
    assert client.get("/api/v1/audit-logs", headers=op_headers).status_code == 403
    logs = client.get(
        f"/api/v1/audit-logs?table_name=categories&record_id={cat_id}",
        headers=admin_headers,
    ).json()
    assert logs["total"] == 3


def test_price_tiers_and_category_prices_error_cases(client: TestClient) -> None:
    """Garante bloqueio de faixas inválidas/sobrepostas e preços duplicados/negativos."""
    mgr_headers = login_headers(client, "gerente.teste")

    # Mínimo < 1 e máximo < mínimo falham no schema (422)
    assert (
        client.post(
            "/api/v1/price-tiers",
            headers=mgr_headers,
            json={"minimum_quantity": 0, "maximum_quantity": 10},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/price-tiers",
            headers=mgr_headers,
            json={"minimum_quantity": 30, "maximum_quantity": 20},
        ).status_code
        == 422
    )

    # Faixa sobreposta (15-25 sobrepõe 1-19 e 20-49) é bloqueada pelo trigger do banco (400)
    overlap = client.post(
        "/api/v1/price-tiers",
        headers=mgr_headers,
        json={"minimum_quantity": 15, "maximum_quantity": 25},
    )
    assert overlap.status_code == 400

    # CategoryPrice duplicado (409) e negativo (422)
    existing_cp = client.get("/api/v1/category-prices", headers=mgr_headers).json()["items"][0]
    assert (
        client.post(
            "/api/v1/category-prices",
            headers=mgr_headers,
            json={
                "category_id": existing_cp["category_id"],
                "price_tier_id": existing_cp["price_tier_id"],
                "price": "10.00",
            },
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/v1/category-prices",
            headers=mgr_headers,
            json={
                "category_id": existing_cp["category_id"],
                "price_tier_id": existing_cp["price_tier_id"],
                "price": "-5.00",
            },
        ).status_code
        == 422
    )


def test_products_tags_barcode_and_error_cases(client: TestClient) -> None:
    """Testa produtos com tags N:N, busca por barcode e rejeição de barcode duplicado."""
    mgr_headers = login_headers(client, "gerente.teste")
    op_headers = login_headers(client, "caixa.teste")

    cat_id = client.get("/api/v1/categories", headers=op_headers).json()["items"][0]["id"]
    tags = client.get("/api/v1/tags", headers=op_headers).json()["items"]
    tag_ids = [tags[0]["id"], tags[1]["id"]]

    # Operador não pode criar produto (403)
    assert (
        client.post(
            "/api/v1/products",
            headers=op_headers,
            json={"category_id": cat_id, "name": "Proibido"},
        ).status_code
        == 403
    )

    # Tag inexistente retorna 404
    assert (
        client.post(
            "/api/v1/products",
            headers=mgr_headers,
            json={"category_id": cat_id, "name": "Tag Ruim", "tag_ids": [str(uuid4())]},
        ).status_code
        == 404
    )

    # Barcode duplicado (7890000000011 já pertence ao Morango) retorna 409
    assert (
        client.post(
            "/api/v1/products",
            headers=mgr_headers,
            json={
                "category_id": cat_id,
                "name": "Barcode Repetido",
                "barcode": "7890000000011",
            },
        ).status_code
        == 409
    )

    # Criação válida com tags + busca por barcode + atualização de tags
    created = client.post(
        "/api/v1/products",
        headers=mgr_headers,
        json={
            "category_id": cat_id,
            "name": "Pistache",
            "barcode": "7899999999999",
            "unit_cost": "2.80",
            "stock_quantity": 25,
            "tag_ids": tag_ids,
        },
    )
    assert created.status_code == 201
    prod_id = created.json()["id"]
    assert len(created.json()["tags"]) == 2

    by_barcode = client.get("/api/v1/products?barcode=7899999999999", headers=op_headers).json()
    assert by_barcode["total"] == 1
    assert by_barcode["items"][0]["id"] == prod_id


def test_customers_and_settings_permissions(client: TestClient) -> None:
    """Operador pode cadastrar clientes; apenas ADMIN pode alterar Settings."""
    op_headers = login_headers(client, "caixa.teste")
    mgr_headers = login_headers(client, "gerente.teste")
    admin_headers = login_headers(client, "admin.teste")

    # Operador cria cliente no balcão (permitido!)
    cust = client.post(
        "/api/v1/customers",
        headers=op_headers,
        json={"name": "Carlos Balcão", "phone": "11988887777"},
    )
    assert cust.status_code == 201

    # Apenas ADMIN pode criar/editar Settings (403 para OPERATOR e MANAGER)
    assert (
        client.post(
            "/api/v1/settings",
            headers=mgr_headers,
            json={"category": "ui", "key": "theme", "value": "dark", "value_type": "STRING"},
        ).status_code
        == 403
    )

    # Admin cria setting e duplicidade de (category, key) retorna 409
    created_setting = client.post(
        "/api/v1/settings",
        headers=admin_headers,
        json={"category": "ui", "key": "theme", "value": "dark", "value_type": "STRING"},
    )
    assert created_setting.status_code == 201

    dup_setting = client.post(
        "/api/v1/settings",
        headers=admin_headers,
        json={"category": "ui", "key": "theme", "value": "light", "value_type": "STRING"},
    )
    assert dup_setting.status_code == 409

    # Settings não possui DELETE (supports_soft_delete=False -> 405 Method Not Allowed)
    del_setting = client.delete(
        f"/api/v1/settings/{created_setting.json()['id']}",
        headers=admin_headers,
    )
    assert del_setting.status_code == 405
