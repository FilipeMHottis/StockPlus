"""Testes completos do fluxo de vendas, simulação de faixa, pagamento múltiplo, estorno e erros."""

from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from tests.conftest import login_headers


def _load_catalog_and_payments(client: TestClient, headers: dict[str, str]):
    products = {
        p["name"]: p for p in client.get("/api/v1/products", headers=headers).json()["items"]
    }
    payment_methods = {
        pm["name"]: pm
        for pm in client.get("/api/v1/payment-methods", headers=headers).json()["items"]
    }
    customers = {
        c["name"]: c for c in client.get("/api/v1/customers", headers=headers).json()["items"]
    }
    statuses = {
        s["name"]: s for s in client.get("/api/v1/order-statuses", headers=headers).json()["items"]
    }
    return products, payment_methods, customers, statuses


def test_simulate_price_tiers_and_error_cases(client: TestClient) -> None:
    """Valida mudança automática de faixa de preço (1-19, 20-49, 50+) e erros na simulação."""
    op_headers = login_headers(client, "caixa.teste")
    admin_headers = login_headers(client, "admin.teste")
    products, _, _, _ = _load_catalog_and_payments(client, op_headers)
    morango = products["Morango"]

    # Faixa 1-19: Morango = R$ 3,50 (10x -> R$ 35,00)
    sim_1 = client.post(
        "/api/v1/sales/simulate",
        headers=op_headers,
        json={"items": [{"product_id": morango["id"], "quantity": 10}]},
    )
    assert sim_1.status_code == 200
    assert Decimal(sim_1.json()["items"][0]["unit_price"]) == Decimal("3.50")

    # Faixa 20-49 somando linhas repetidas do mesmo produto (10 + 10 = 20 -> R$ 3,00)
    sim_2 = client.post(
        "/api/v1/sales/simulate",
        headers=op_headers,
        json={
            "items": [
                {"product_id": morango["id"], "quantity": 10},
                {"product_id": morango["id"], "quantity": 10},
            ]
        },
    )
    assert sim_2.status_code == 200
    assert sim_2.json()["total_quantity"] == 20
    assert Decimal(sim_2.json()["items"][0]["unit_price"]) == Decimal("3.00")

    # Faixa 50+: Morango = R$ 2,50
    sim_3 = client.post(
        "/api/v1/sales/simulate",
        headers=op_headers,
        json={"items": [{"product_id": morango["id"], "quantity": 50}]},
    )
    assert sim_3.status_code == 200
    assert Decimal(sim_3.json()["items"][0]["unit_price"]) == Decimal("2.50")

    # Erros na simulação: carrinho vazio (422), produto inexistente (404), desconto maior que subtotal (400)
    assert client.post("/api/v1/sales/simulate", headers=op_headers, json={"items": []}).status_code == 422
    assert (
        client.post(
            "/api/v1/sales/simulate",
            headers=op_headers,
            json={"items": [{"product_id": str(uuid4()), "quantity": 1}]},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/sales/simulate",
            headers=op_headers,
            json={"items": [{"product_id": morango["id"], "quantity": 1}], "discount": "99.00"},
        ).status_code
        == 400
    )

    # Categoria sem preço cadastrado na faixa deve retornar 400 claro
    new_cat = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Sem Tabela"},
    ).json()
    new_prod = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"category_id": new_cat["id"], "name": "Sabor Sem Preço", "stock_quantity": 10},
    ).json()
    no_price = client.post(
        "/api/v1/sales/simulate",
        headers=op_headers,
        json={"items": [{"product_id": new_prod["id"], "quantity": 2}]},
    )
    assert no_price.status_code == 400


def test_create_sale_errors_and_atomic_rollback_on_insufficient_stock(client: TestClient) -> None:
    """Garante que erros financeiros ou falta de estoque não gravam venda parcial."""
    op_headers = login_headers(client, "caixa.teste")
    products, payment_methods, _, _ = _load_catalog_and_payments(client, op_headers)
    morango = products["Morango"]
    limao = products["Limão Zero"]
    pix = payment_methods["Pix"]

    morango_stock_before = morango["stock_quantity"]
    sales_count_before = client.get("/api/v1/sales", headers=op_headers).json()["total"]

    # 1. Finalizar sem pagamentos -> 400
    assert (
        client.post(
            "/api/v1/sales",
            headers=op_headers,
            json={"items": [{"product_id": morango["id"], "quantity": 2}], "payments": []},
        ).status_code
        == 400
    )

    # 2. Soma dos pagamentos errada -> 400
    assert (
        client.post(
            "/api/v1/sales",
            headers=op_headers,
            json={
                "items": [{"product_id": morango["id"], "quantity": 2}],
                "payments": [{"payment_method_id": pix["id"], "amount": "5.00"}],
            },
        ).status_code
        == 400
    )

    # 3. Desconto maior que subtotal + acréscimo -> 400
    assert (
        client.post(
            "/api/v1/sales",
            headers=op_headers,
            json={
                "items": [{"product_id": morango["id"], "quantity": 1}],
                "discount": "50.00",
                "payments": [{"payment_method_id": pix["id"], "amount": "1.00"}],
            },
        ).status_code
        == 400
    )

    # 4. Cliente inexistente -> 404; forma de pagamento inexistente -> 404
    assert (
        client.post(
            "/api/v1/sales",
            headers=op_headers,
            json={
                "customer_id": str(uuid4()),
                "items": [{"product_id": morango["id"], "quantity": 1}],
                "payments": [{"payment_method_id": pix["id"], "amount": "3.50"}],
            },
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/sales",
            headers=op_headers,
            json={
                "items": [{"product_id": morango["id"], "quantity": 1}],
                "payments": [{"payment_method_id": str(uuid4()), "amount": "3.50"}],
            },
        ).status_code
        == 404
    )

    # 5. Falta de estoque no 2º item deve abortar a transação inteira (1º item NÃO baixa!)
    #    Total = 1004 unidades -> faixa 50+: Morango (5 * 2,50 = 12,50) + Limão Zero (999 * 4,50 = 4495,50) = 4508,00
    insufficient = client.post(
        "/api/v1/sales",
        headers=op_headers,
        json={
            "items": [
                {"product_id": morango["id"], "quantity": 5},
                {"product_id": limao["id"], "quantity": 999},
            ],
            "payments": [{"payment_method_id": pix["id"], "amount": "4508.00"}],
        },
    )
    assert insufficient.status_code == 409

    # Confirma rollback completo: estoque do Morango intacto e nenhuma venda nova criada
    morango_after = client.get(f"/api/v1/products/{morango['id']}", headers=op_headers).json()
    sales_count_after = client.get("/api/v1/sales", headers=op_headers).json()["total"]
    assert morango_after["stock_quantity"] == morango_stock_before
    assert sales_count_after == sales_count_before


def test_full_split_payment_open_order_and_cancellation_flows(client: TestClient) -> None:
    """Testa venda sem cliente com 3 pagamentos, venda aberta (Open) e cancelamentos."""
    op_headers = login_headers(client, "caixa.teste")
    admin_headers = login_headers(client, "admin.teste")
    products, payment_methods, customers, statuses = _load_catalog_and_payments(client, op_headers)

    morango = products["Morango"]
    chocolate = products["Chocolate Belga"]
    dinheiro = payment_methods["Dinheiro"]
    pix = payment_methods["Pix"]
    credito = payment_methods["Cartão de Crédito"]
    maria = customers["Maria Silva"]

    morango_before = morango["stock_quantity"]
    choc_before = chocolate["stock_quantity"]

    # 1. Venda rápida SEM cliente, 25 unidades (faixa 20-49: R$ 90,00) com 3 formas de pagamento
    sale_resp = client.post(
        "/api/v1/sales",
        headers=op_headers,
        json={
            "customer_id": None,
            "items": [
                {"product_id": morango["id"], "quantity": 15},
                {"product_id": chocolate["id"], "quantity": 10},
            ],
            "payments": [
                {"payment_method_id": dinheiro["id"], "amount": "20.00"},
                {"payment_method_id": pix["id"], "amount": "20.00"},
                {"payment_method_id": credito["id"], "amount": "50.00"},
            ],
            "notes": "Venda com 3 formas de pagamento",
        },
    )
    assert sale_resp.status_code == 201
    sale = sale_resp.json()
    assert sale["customer_id"] is None
    assert sale["order_status_id"] == statuses["Finished"]["id"]
    assert Decimal(sale["total_amount"]) == Decimal("90.00")
    assert Decimal(sale["total_fee_amount"]) == Decimal("3.00")
    assert len(sale["payments"]) == 3

    # Operador NÃO pode cancelar venda (403)
    assert client.post(f"/api/v1/sales/{sale['id']}/cancel", headers=op_headers).status_code == 403

    # Admin cancela a venda e o estoque volta ao valor exato inicial
    cancelled = client.post(
        f"/api/v1/sales/{sale['id']}/cancel",
        headers=admin_headers,
        json={"notes": "Desistência"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["order_status_id"] == statuses["Cancelled"]["id"]

    # Tentar cancelar novamente a mesma venda retorna 409 Conflict
    assert (
        client.post(f"/api/v1/sales/{sale['id']}/cancel", headers=admin_headers).status_code == 409
    )
    # Cancelar pedido inexistente retorna 404
    assert client.post(f"/api/v1/sales/{uuid4()}/cancel", headers=admin_headers).status_code == 404

    assert (
        client.get(f"/api/v1/products/{morango['id']}", headers=op_headers).json()["stock_quantity"]
        == morango_before
    )
    assert (
        client.get(f"/api/v1/products/{chocolate['id']}", headers=op_headers).json()["stock_quantity"]
        == choc_before
    )

    # 2. Venda aberta (`finalize = false`) com cliente e acréscimo: NÃO baixa estoque ainda
    open_sale = client.post(
        "/api/v1/sales",
        headers=op_headers,
        json={
            "customer_id": maria["id"],
            "items": [{"product_id": morango["id"], "quantity": 2}],
            "surcharge": "1.50",
            "payments": [],
            "finalize": False,
        },
    )
    assert open_sale.status_code == 201
    open_data = open_sale.json()
    assert open_data["order_status_id"] == statuses["Open"]["id"]
    assert Decimal(open_data["total_amount"]) == Decimal("8.50")  # (2 * 3.50) + 1.50
    assert (
        client.get(f"/api/v1/products/{morango['id']}", headers=op_headers).json()["stock_quantity"]
        == morango_before
    )

    # Cancelar pedido `Open` não deve gerar estorno de estoque indevido
    cancel_open = client.post(
        f"/api/v1/sales/{open_data['id']}/cancel",
        headers=admin_headers,
    )
    assert cancel_open.status_code == 200
    assert (
        client.get(f"/api/v1/products/{morango['id']}", headers=op_headers).json()["stock_quantity"]
        == morango_before
    )
