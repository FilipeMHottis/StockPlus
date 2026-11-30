"""Testes de operações de negócio (vendas, pagamentos múltiplos, estoque e cancelamento).

Simula diretamente no PostgreSQL as operações transacionais que o backend
FastAPI executará, garantindo que o modelo suporta todo o fluxo real sem falhas:
1. Venda rápida sem cliente (`customer_id NULL`), precificação automática por
   faixa de quantidade (`PriceTier` + `CategoryPrice`), pagamento múltiplo
   (`Pix` + `Cartão de Crédito`) com cálculo e snapshot de taxas, baixa atômica
   de estoque (`products.stock_quantity` + `stock_movements`) e auditoria.
2. Venda com cliente identificado, desconto e validação das CHECK constraints
   financeiras (`total_amount`, `subtotal`, `net_amount`).
3. Cancelamento de venda com estorno de estoque (`Order Cancellation`) e
   registro de auditoria (`AuditLog`).
"""

import json
from decimal import Decimal, ROUND_HALF_UP

import pg8000.dbapi

from conftest import assert_raises_db_error


def _quantize_money(value: Decimal) -> Decimal:
    """Arredonda valores monetários para 2 casas decimais (padrão financeiro)."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def test_quick_sale_without_customer_tier_pricing_and_split_payment(
    db_conn: pg8000.dbapi.Connection,
) -> None:
    """Simula uma venda completa de balcão sem cliente e com pagamento dividido.

    Fluxo testado:
    - Seleção de 25 unidades (15x Morango [Tradicional] + 10x Chocolate Belga [Gourmet]).
    - Descoberta automática da faixa `20 - 49` no banco via `price_tiers`.
    - Busca automática de preço em `category_prices` (R$ 3,00 e R$ 4,50).
    - Pagamento dividido em `Pix` (R$ 40,00) + `Cartão de Crédito` (R$ 50,00,
      taxa 4,99% + R$ 0,50 fixa = R$ 3,00; líquido = R$ 47,00).
    - Baixa de estoque com `SELECT ... FOR UPDATE`, registro em `stock_movements`
      vinculado ao pedido e log em `audit_logs`.
    """
    cur = db_conn.cursor()

    # 1. Busca operador de caixa e status 'Finished'
    cur.execute("SELECT id FROM users WHERE username = 'caixa.teste'")
    user_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM order_statuses WHERE name = 'Finished'")
    finished_status_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM stock_movement_reasons WHERE name = 'Sale'")
    sale_reason_id = cur.fetchone()[0]

    # 2. Trava e lê os produtos que serão vendidos (simula concorrência segura)
    cart = [
        {"name": "Morango", "qty": 15},
        {"name": "Chocolate Belga", "qty": 10},
    ]
    total_quantity = sum(item["qty"] for item in cart)
    assert total_quantity == 25

    # Descobre automaticamente a faixa de preço correspondente à quantidade total (25 -> 20..49)
    cur.execute(
        """
        SELECT id, minimum_quantity, maximum_quantity
        FROM price_tiers
        WHERE active = true
          AND minimum_quantity <= %s
          AND (maximum_quantity IS NULL OR maximum_quantity >= %s)
        """,
        (total_quantity, total_quantity),
    )
    tier_row = cur.fetchone()
    assert tier_row is not None
    tier_id, min_q, max_q = tier_row
    assert (min_q, max_q) == (20, 49)

    # Carrega dados atuais dos produtos + preço unitário da categoria na faixa encontrada
    resolved_items = []
    subtotal = Decimal("0.00")
    for entry in cart:
        cur.execute(
            """
            SELECT p.id, p.category_id, p.unit_cost, p.stock_quantity, cp.price
            FROM products p
            JOIN category_prices cp
              ON cp.category_id = p.category_id
             AND cp.price_tier_id = %s
             AND cp.active = true
            WHERE p.name = %s
            FOR UPDATE OF p
            """,
            (tier_id, entry["name"]),
        )
        prod_id, cat_id, unit_cost, stock_before, unit_price = cur.fetchone()
        assert stock_before >= entry["qty"], f"Estoque insuficiente para {entry['name']}"

        item_subtotal = _quantize_money(unit_price * entry["qty"])
        subtotal += item_subtotal
        resolved_items.append(
            {
                "product_id": prod_id,
                "category_id": cat_id,
                "price_tier_id": tier_id,
                "quantity": entry["qty"],
                "unit_cost": unit_cost,
                "unit_price": unit_price,
                "subtotal": item_subtotal,
                "stock_before": stock_before,
            }
        )

    # Para 15x R$ 3,00 + 10x R$ 4,50 o subtotal esperado é R$ 90,00
    assert subtotal == Decimal("90.00")

    # 3. Prepara pagamento múltiplo: R$ 40,00 no Pix + R$ 50,00 no Cartão de Crédito
    split_payments_input = [
        ("Pix", Decimal("40.00")),
        ("Cartão de Crédito", Decimal("50.00")),
    ]
    resolved_payments = []
    total_fee_amount = Decimal("0.00")

    for method_name, amount in split_payments_input:
        cur.execute(
            """
            SELECT id, percentage_fee, fixed_fee, settlement_days
            FROM payment_methods
            WHERE name = %s AND active = true
            """,
            (method_name,),
        )
        pm_id, pct_fee, fixed_fee, settlement_days = cur.fetchone()
        fee_amount = _quantize_money((amount * pct_fee / Decimal("100")) + fixed_fee)
        net_amount = _quantize_money(amount - fee_amount)
        total_fee_amount += fee_amount
        resolved_payments.append(
            {
                "payment_method_id": pm_id,
                "amount": amount,
                "percentage_fee": pct_fee,
                "fixed_fee": fixed_fee,
                "fee_amount": fee_amount,
                "net_amount": net_amount,
                "settlement_days": settlement_days,
            }
        )

    # Soma dos pagamentos deve igualar exatamente o total da venda
    assert sum(p["amount"] for p in resolved_payments) == subtotal

    # 4. Cria a venda (`customer_id = NULL` -> cliente opcional!)
    cur.execute(
        """
        INSERT INTO sale_orders (
            customer_id, user_id, order_status_id,
            total_quantity, subtotal, discount, surcharge, total_amount, total_fee_amount, notes
        )
        VALUES (NULL, %s, %s, %s, %s, 0.00, 0.00, %s, %s, %s)
        RETURNING id
        """,
        (
            user_id,
            finished_status_id,
            total_quantity,
            subtotal,
            subtotal,
            total_fee_amount,
            "Teste automatizado: venda sem cliente e pagamento múltiplo",
        ),
    )
    order_id = cur.fetchone()[0]

    # 5. Insere os itens, baixa o estoque e registra movimentações vinculadas ao pedido
    for item in resolved_items:
        cur.execute(
            """
            INSERT INTO order_items (
                order_id, product_id, category_id, price_tier_id,
                quantity, unit_cost, unit_price, subtotal
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                order_id,
                item["product_id"],
                item["category_id"],
                item["price_tier_id"],
                item["quantity"],
                item["unit_cost"],
                item["unit_price"],
                item["subtotal"],
            ),
        )

        cur.execute(
            "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s RETURNING stock_quantity",
            (item["quantity"], item["product_id"]),
        )
        stock_after = cur.fetchone()[0]
        assert stock_after == item["stock_before"] - item["quantity"]

        cur.execute(
            """
            INSERT INTO stock_movements (
                product_id, user_id, stock_movement_reason_id, sale_order_id, quantity, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                item["product_id"],
                user_id,
                sale_reason_id,
                order_id,
                item["quantity"],
                "Baixa por venda de teste",
            ),
        )

    # 6. Registra as parcelas de pagamento múltiplo com snapshot das taxas
    for pay in resolved_payments:
        cur.execute(
            """
            INSERT INTO sale_order_payments (
                order_id, payment_method_id, amount,
                percentage_fee, fixed_fee, fee_amount, net_amount, settlement_days
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                order_id,
                pay["payment_method_id"],
                pay["amount"],
                pay["percentage_fee"],
                pay["fixed_fee"],
                pay["fee_amount"],
                pay["net_amount"],
                pay["settlement_days"],
            ),
        )

    # 7. Registra criação do pedido no AuditLog
    cur.execute(
        """
        INSERT INTO audit_logs (user_id, table_name, record_id, action, old_data, new_data)
        VALUES (%s, 'sale_orders', %s, 'INSERT', NULL, %s::jsonb)
        """,
        (
            user_id,
            order_id,
            json.dumps({"total_quantity": total_quantity, "total_amount": str(subtotal)}),
        ),
    )

    # 8. Validação final consolidada no banco
    cur.execute(
        """
        SELECT customer_id, total_amount, total_fee_amount
        FROM sale_orders
        WHERE id = %s
        """,
        (order_id,),
    )
    saved_customer_id, saved_total, saved_fee = cur.fetchone()
    assert saved_customer_id is None
    assert saved_total == Decimal("90.00")
    # Taxa do Cartão de Crédito sobre 50,00: (50 * 4,99%) + 0,50 = 2,495 + 0,50 = 3,00
    assert saved_fee == Decimal("3.00")

    cur.execute(
        "SELECT count(*), sum(amount), sum(net_amount) FROM sale_order_payments WHERE order_id = %s",
        (order_id,),
    )
    pay_count, pay_sum, net_sum = cur.fetchone()
    assert pay_count == 2
    assert pay_sum == Decimal("90.00")
    assert net_sum == Decimal("87.00")


def test_sale_financial_check_constraints(db_conn: pg8000.dbapi.Connection) -> None:
    """Garante que inconsistências matemáticas em vendas, itens e pagamentos são rejeitadas."""
    cur = db_conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = 'caixa.teste'")
    user_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM order_statuses WHERE name = 'Open'")
    open_status_id = cur.fetchone()[0]
    cur.execute("SELECT id, category_id FROM products WHERE name = 'Limão Zero'")
    product_id, category_id = cur.fetchone()
    cur.execute("SELECT id FROM price_tiers WHERE minimum_quantity = 1")
    tier_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM payment_methods WHERE name = 'Pix'")
    pix_id = cur.fetchone()[0]

    # 1. `total_amount` divergente de `subtotal - discount + surcharge` deve falhar (23514)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO sale_orders (
            customer_id, user_id, order_status_id,
            total_quantity, subtotal, discount, surcharge, total_amount
        )
        VALUES (NULL, %s, %s, 2, 11.00, 1.00, 0.00, 99.99)
        """,
        (user_id, open_status_id),
        expected_sqlstate="23514",
    )

    # Cria pedido válido para testar erros em `order_items` e `sale_order_payments`
    cur.execute(
        """
        INSERT INTO sale_orders (
            customer_id, user_id, order_status_id,
            total_quantity, subtotal, discount, surcharge, total_amount
        )
        VALUES (NULL, %s, %s, 2, 11.00, 0.00, 0.00, 11.00)
        RETURNING id
        """,
        (user_id, open_status_id),
    )
    order_id = cur.fetchone()[0]

    # 2. `order_items.subtotal` != `quantity * unit_price` deve falhar (23514)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO order_items (
            order_id, product_id, category_id, price_tier_id,
            quantity, unit_cost, unit_price, subtotal
        )
        VALUES (%s, %s, %s, %s, 2, 2.00, 5.50, 10.00)
        """,
        (order_id, product_id, category_id, tier_id),
        expected_sqlstate="23514",
    )

    # 3. `sale_order_payments.net_amount` != `amount - fee_amount` deve falhar (23514)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO sale_order_payments (
            order_id, payment_method_id, amount,
            percentage_fee, fixed_fee, fee_amount, net_amount, settlement_days
        )
        VALUES (%s, %s, 11.00, 0.00, 0.00, 1.00, 11.00, 0)
        """,
        (order_id, pix_id),
        expected_sqlstate="23514",
    )


def test_order_cancellation_reverts_stock_with_audit_trail(
    db_conn: pg8000.dbapi.Connection,
) -> None:
    """Simula o cancelamento de uma venda existente, estornando estoque e auditando."""
    cur = db_conn.cursor()

    # Usa a Venda Teste 2 (5x Limão Zero) carregada pelo `test_data.sql`
    order_id = "99999999-9999-9999-9999-999999999902"

    cur.execute("SELECT id FROM users WHERE username = 'gerente.teste'")
    manager_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM order_statuses WHERE name = 'Cancelled'")
    cancelled_status_id = cur.fetchone()[0]

    cur.execute("SELECT id FROM stock_movement_reasons WHERE name = 'Order Cancellation'")
    cancel_reason_id = cur.fetchone()[0]

    # Lê o status atual e o estoque atual dos itens do pedido
    cur.execute("SELECT order_status_id FROM sale_orders WHERE id = %s FOR UPDATE", (order_id,))
    old_status_id = cur.fetchone()[0]

    cur.execute(
        """
        SELECT oi.product_id, oi.quantity, p.stock_quantity
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = %s
        FOR UPDATE OF p
        """,
        (order_id,),
    )
    items_to_revert = cur.fetchall()
    assert len(items_to_revert) == 1
    prod_id, sold_qty, stock_before_cancel = items_to_revert[0]

    # Atualiza status da venda para Cancelled
    cur.execute(
        "UPDATE sale_orders SET order_status_id = %s WHERE id = %s",
        (cancelled_status_id, order_id),
    )

    # Estorna o estoque e registra movimentação vinculada ao mesmo pedido
    cur.execute(
        "UPDATE products SET stock_quantity = stock_quantity + %s WHERE id = %s RETURNING stock_quantity",
        (sold_qty, prod_id),
    )
    stock_after_cancel = cur.fetchone()[0]
    assert stock_after_cancel == stock_before_cancel + sold_qty

    cur.execute(
        """
        INSERT INTO stock_movements (
            product_id, user_id, stock_movement_reason_id, sale_order_id, quantity, notes
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (prod_id, manager_id, cancel_reason_id, order_id, sold_qty, "Estorno por cancelamento de venda"),
    )

    # Grava auditoria do cancelamento (UPDATE com old_data e new_data)
    cur.execute(
        """
        INSERT INTO audit_logs (user_id, table_name, record_id, action, old_data, new_data)
        VALUES (%s, 'sale_orders', %s, 'UPDATE', %s::jsonb, %s::jsonb)
        """,
        (
            manager_id,
            order_id,
            json.dumps({"order_status_id": str(old_status_id)}),
            json.dumps({"order_status_id": str(cancelled_status_id)}),
        ),
    )

    # Confirma que existem 2 movimentações ligadas a este pedido: 1 EXIT (Sale) e 1 ENTRY (Order Cancellation)
    cur.execute(
        """
        SELECT smr.movement_type, sm.quantity
        FROM stock_movements sm
        JOIN stock_movement_reasons smr ON smr.id = sm.stock_movement_reason_id
        WHERE sm.sale_order_id = %s
        ORDER BY sm.created_at, smr.movement_type
        """,
        (order_id,),
    )
    movements = cur.fetchall()
    assert len(movements) == 2
    assert {m[0] for m in movements} == {"EXIT", "ENTRY"}
    assert all(m[1] == sold_qty for m in movements)
