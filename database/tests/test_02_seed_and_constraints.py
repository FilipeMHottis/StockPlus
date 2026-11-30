"""Testes de dados iniciais (seeds), constraints e triggers do banco Stock Plus.

Valida:
1. Presença dos dados essenciais (`order_statuses`, `stock_movement_reasons`) e
   dos dados fictícios de teste (`test_data.sql`).
2. Regras de integridade de `price_tiers` (sem faixa < 1, sem sobreposição,
   apenas uma faixa aberta ativa).
3. Índice único parcial em `products.barcode` (aceita múltiplos NULL, rejeita
   códigos de barras duplicados).
4. Regras de `audit_logs` e atualização automática de `updated_at`.
"""

import time
from decimal import Decimal

import pg8000.dbapi

from conftest import assert_raises_db_error


def test_essential_and_test_seeds_loaded(db_conn: pg8000.dbapi.Connection) -> None:
    """Verifica se os dados essenciais e fictícios de teste estão presentes."""
    cur = db_conn.cursor()

    # Status essenciais obrigatórios
    cur.execute("SELECT name FROM order_statuses")
    statuses = {row[0] for row in cur.fetchall()}
    assert {"Open", "Finished", "Cancelled"}.issubset(statuses)

    # Motivos de movimentação de estoque essenciais + de teste
    cur.execute("SELECT name FROM stock_movement_reasons")
    reasons = {row[0] for row in cur.fetchall()}
    assert {"Sale", "Order Cancellation", "Production", "Loss"}.issubset(reasons)

    # Verifica presença dos dados fictícios mínimos
    cur.execute("SELECT count(*) FROM users")
    assert cur.fetchone()[0] >= 3

    cur.execute("SELECT count(*) FROM products")
    assert cur.fetchone()[0] >= 4

    cur.execute("SELECT count(*) FROM sale_orders")
    assert cur.fetchone()[0] >= 2


def test_price_tier_constraints_and_overlap_trigger(db_conn: pg8000.dbapi.Connection) -> None:
    """Garante que faixas de preço inválidas ou sobrepostas são bloqueadas no banco."""
    # 1. Quantidade mínima deve ser >= 1.
    #    Usamos (0, 0) para não sobrepor a faixa 1-19 no trigger BEFORE INSERT,
    #    validando diretamente a CHECK constraint (SQLSTATE 23514).
    assert_raises_db_error(
        db_conn,
        "INSERT INTO price_tiers (minimum_quantity, maximum_quantity) VALUES (%s, %s)",
        (0, 0),
        expected_sqlstate="23514",
    )

    # 2. Quantidade máxima não pode ser menor que a mínima (active = false pula o
    #    trigger de sobreposição e atinge diretamente a CHECK constraint 23514).
    assert_raises_db_error(
        db_conn,
        "INSERT INTO price_tiers (minimum_quantity, maximum_quantity, active) VALUES (%s, %s, false)",
        (30, 20),
        expected_sqlstate="23514",
    )

    # 3. Faixa sobreposta às já existentes (1-19, 20-49, 50+) deve disparar trigger P0001
    assert_raises_db_error(
        db_conn,
        "INSERT INTO price_tiers (minimum_quantity, maximum_quantity) VALUES (%s, %s)",
        (15, 25),
        expected_sqlstate="P0001",
    )

    # 4. Não pode existir outra faixa ativa aberta (maximum_quantity IS NULL)
    cur = db_conn.cursor()
    cur.execute("UPDATE price_tiers SET active = false WHERE maximum_quantity IS NULL")
    cur.execute(
        "INSERT INTO price_tiers (minimum_quantity, maximum_quantity, active) VALUES (50, NULL, true)"
    )
    assert_raises_db_error(
        db_conn,
        "INSERT INTO price_tiers (minimum_quantity, maximum_quantity, active) VALUES (%s, NULL, true)",
        (100,),
        expected_sqlstate="P0001",
    )


def test_product_barcode_partial_unique_index(db_conn: pg8000.dbapi.Connection) -> None:
    """Múltiplos produtos podem ter barcode NULL, mas códigos preenchidos não podem repetir."""
    cur = db_conn.cursor()
    cur.execute("SELECT id FROM categories LIMIT 1")
    category_id = cur.fetchone()[0]

    # Dois produtos diferentes com barcode = NULL devem ser aceitos normalmente
    cur.execute(
        """
        INSERT INTO products (category_id, name, barcode, unit_cost, stock_quantity)
        VALUES (%s, %s, NULL, %s, %s), (%s, %s, NULL, %s, %s)
        """,
        (category_id, "Sabor Sem Código A", Decimal("1.50"), 10, category_id, "Sabor Sem Código B", Decimal("1.50"), 10),
    )

    # Tentar cadastrar um produto com código de barras já existente deve falhar (23505)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO products (category_id, name, barcode, unit_cost, stock_quantity)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (category_id, "Sabor Duplicado", "7890000000011", Decimal("1.50"), 5),
        expected_sqlstate="23505",
    )


def test_category_price_uniqueness_and_non_negative_price(db_conn: pg8000.dbapi.Connection) -> None:
    """Impede preço negativo e duplicidade de preço para mesma (categoria, faixa)."""
    cur = db_conn.cursor()
    cur.execute("SELECT category_id, price_tier_id FROM category_prices LIMIT 1")
    category_id, price_tier_id = cur.fetchone()

    # Duplicar a combinação (category_id, price_tier_id) deve violar UNIQUE (23505)
    assert_raises_db_error(
        db_conn,
        "INSERT INTO category_prices (category_id, price_tier_id, price) VALUES (%s, %s, %s)",
        (category_id, price_tier_id, Decimal("9.99")),
        expected_sqlstate="23505",
    )

    # Criar nova categoria e tentar preço negativo deve violar CHECK (23514)
    cur.execute("INSERT INTO categories (name) VALUES ('Teste Negativo') RETURNING id")
    new_cat_id = cur.fetchone()[0]
    assert_raises_db_error(
        db_conn,
        "INSERT INTO category_prices (category_id, price_tier_id, price) VALUES (%s, %s, %s)",
        (new_cat_id, price_tier_id, Decimal("-1.00")),
        expected_sqlstate="23514",
    )


def test_audit_log_action_payload_constraint(db_conn: pg8000.dbapi.Connection) -> None:
    """Valida que AuditLog exige old_data/new_data coerentes com INSERT/UPDATE/DELETE."""
    fake_record_id = "dddddddd-dddd-dddd-dddd-dddddddddddd"

    # INSERT com old_data preenchido deve ser rejeitado (23514)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO audit_logs (user_id, table_name, record_id, action, old_data, new_data)
        VALUES (NULL, 'products', %s, 'INSERT', %s::jsonb, %s::jsonb)
        """,
        (fake_record_id, '{"a": 1}', '{"a": 2}'),
        expected_sqlstate="23514",
    )

    # DELETE com new_data preenchido deve ser rejeitado (23514)
    assert_raises_db_error(
        db_conn,
        """
        INSERT INTO audit_logs (user_id, table_name, record_id, action, old_data, new_data)
        VALUES (NULL, 'products', %s, 'DELETE', %s::jsonb, %s::jsonb)
        """,
        (fake_record_id, '{"a": 1}', '{"a": 1}'),
        expected_sqlstate="23514",
    )

    # INSERT válido (old_data = NULL, new_data != NULL) deve funcionar
    cur = db_conn.cursor()
    cur.execute(
        """
        INSERT INTO audit_logs (user_id, table_name, record_id, action, old_data, new_data)
        VALUES (NULL, 'products', %s, 'INSERT', NULL, %s::jsonb)
        RETURNING id
        """,
        (fake_record_id, '{"name": "Teste"}'),
    )
    assert cur.fetchone()[0] is not None


def test_updated_at_trigger_updates_timestamp(db_conn: pg8000.dbapi.Connection) -> None:
    """Confirma que o trigger `set_updated_at()` atualiza `updated_at` em UPDATEs."""
    cur = db_conn.cursor()
    # Insere um registro com created_at/updated_at antigos para testar avanço do timestamp
    cur.execute(
        """
        INSERT INTO tags (name, created_at, updated_at)
        VALUES ('Tag Temporal', TIMESTAMP '2025-01-01 10:00:00', TIMESTAMP '2025-01-01 10:00:00')
        RETURNING id, updated_at
        """
    )
    tag_id, initial_updated_at = cur.fetchone()

    # Pequena pausa simbólica e atualização do registro
    time.sleep(0.01)
    cur.execute(
        "UPDATE tags SET description = 'Atualizada' WHERE id = %s RETURNING updated_at",
        (tag_id,),
    )
    new_updated_at = cur.fetchone()[0]

    assert new_updated_at > initial_updated_at
