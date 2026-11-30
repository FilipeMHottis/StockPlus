"""Testes estruturais do schema PostgreSQL do Stock Plus.

Valida se todas as 17 tabelas especificadas em `database.md` e `01_schema.sql`
foram criadas corretamente, com suas respectivas colunas, tipos ENUM,
índices únicos e triggers automáticos.
"""

import pg8000.dbapi

# Mapa completo das 17 tabelas esperadas e suas colunas exatas na ordem esperada
EXPECTED_SCHEMA: dict[str, list[str]] = {
    "categories": [
        "id",
        "name",
        "description",
        "color",
        "icon",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "price_tiers": [
        "id",
        "minimum_quantity",
        "maximum_quantity",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "category_prices": [
        "id",
        "category_id",
        "price_tier_id",
        "price",
        "active",
        "created_at",
        "updated_at",
    ],
    "products": [
        "id",
        "category_id",
        "name",
        "description",
        "barcode",
        "unit_cost",
        "stock_quantity",
        "image",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "tags": [
        "id",
        "name",
        "description",
        "active",
        "created_at",
        "updated_at",
    ],
    "product_tags": [
        "product_id",
        "tag_id",
        "created_at",
    ],
    "customers": [
        "id",
        "name",
        "phone",
        "email",
        "notes",
        "document",
        "active",
        "created_at",
        "updated_at",
    ],
    "payment_methods": [
        "id",
        "name",
        "percentage_fee",
        "fixed_fee",
        "settlement_days",
        "color",
        "icon",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "order_statuses": [
        "id",
        "name",
        "color",
        "icon",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "users": [
        "id",
        "name",
        "username",
        "password_hash",
        "role",
        "active",
        "created_at",
        "updated_at",
    ],
    "sale_orders": [
        "id",
        "customer_id",
        "user_id",
        "order_status_id",
        "total_quantity",
        "subtotal",
        "discount",
        "surcharge",
        "total_amount",
        "total_fee_amount",
        "notes",
        "created_at",
        "updated_at",
    ],
    "sale_order_payments": [
        "id",
        "order_id",
        "payment_method_id",
        "amount",
        "percentage_fee",
        "fixed_fee",
        "fee_amount",
        "net_amount",
        "settlement_days",
        "created_at",
    ],
    "order_items": [
        "id",
        "order_id",
        "product_id",
        "category_id",
        "price_tier_id",
        "quantity",
        "unit_cost",
        "unit_price",
        "subtotal",
        "created_at",
    ],
    "stock_movement_reasons": [
        "id",
        "name",
        "movement_type",
        "affects_stock",
        "display_order",
        "active",
        "created_at",
        "updated_at",
    ],
    "stock_movements": [
        "id",
        "product_id",
        "user_id",
        "stock_movement_reason_id",
        "sale_order_id",
        "quantity",
        "notes",
        "created_at",
    ],
    "settings": [
        "id",
        "category",
        "key",
        "value",
        "value_type",
        "description",
        "editable",
        "created_at",
        "updated_at",
    ],
    "audit_logs": [
        "id",
        "user_id",
        "table_name",
        "record_id",
        "action",
        "old_data",
        "new_data",
        "created_at",
    ],
}

# Tipos ENUM customizados e seus respectivos valores permitidos
EXPECTED_ENUMS: dict[str, list[str]] = {
    "movement_type_enum": ["ENTRY", "EXIT"],
    "user_role_enum": ["ADMIN", "MANAGER", "OPERATOR"],
    "setting_value_type_enum": ["STRING", "INTEGER", "DECIMAL", "BOOLEAN", "JSON"],
    "audit_action_enum": ["INSERT", "UPDATE", "DELETE"],
}


def test_all_17_tables_exist(db_conn: pg8000.dbapi.Connection) -> None:
    """Garante que todas as 17 tabelas do modelo existem no schema `public`."""
    cur = db_conn.cursor()
    cur.execute(
        """
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
        ORDER BY tablename
        """
    )
    actual_tables = {row[0] for row in cur.fetchall()}
    expected_tables = set(EXPECTED_SCHEMA.keys())

    assert actual_tables == expected_tables, (
        f"Diferença nas tabelas! Faltando: {expected_tables - actual_tables}; "
        f"Extras: {actual_tables - expected_tables}"
    )


def test_every_table_has_expected_columns(db_conn: pg8000.dbapi.Connection) -> None:
    """Verifica coluna por coluna de todas as 17 tabelas via information_schema."""
    cur = db_conn.cursor()
    for table_name, expected_cols in EXPECTED_SCHEMA.items():
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table_name,),
        )
        actual_cols = [row[0] for row in cur.fetchall()]
        assert actual_cols == expected_cols, (
            f"Colunas divergentes na tabela '{table_name}': "
            f"esperado={expected_cols}, obtido={actual_cols}"
        )


def test_custom_enums_and_values(db_conn: pg8000.dbapi.Connection) -> None:
    """Confirma que os 4 tipos ENUM existem com exatamente os valores definidos."""
    cur = db_conn.cursor()
    for enum_name, expected_values in EXPECTED_ENUMS.items():
        cur.execute(
            """
            SELECT e.enumlabel
            FROM pg_type t
            JOIN pg_enum e ON e.enumtypid = t.oid
            WHERE t.typname = %s
            ORDER BY e.enumsortorder
            """,
            (enum_name,),
        )
        actual_values = [row[0] for row in cur.fetchall()]
        assert actual_values == expected_values, (
            f"Valores incorretos no ENUM '{enum_name}': "
            f"esperado={expected_values}, obtido={actual_values}"
        )


def test_key_unique_indexes_and_triggers_exist(db_conn: pg8000.dbapi.Connection) -> None:
    """Valida a existência de índices únicos críticos e triggers de integridade."""
    cur = db_conn.cursor()

    # Índices únicos parciais / compostos criados explicitamente
    cur.execute(
        """
        SELECT indexname
        FROM pg_indexes
        WHERE schemaname = 'public'
        """
    )
    indexes = {row[0] for row in cur.fetchall()}
    for required_idx in (
        "uq_products_barcode",
        "uq_price_tiers_active_open_max",
        "uq_category_prices_category_tier",
        "uq_settings_category_key",
    ):
        assert required_idx in indexes, f"Índice único obrigatório ausente: {required_idx}"

    # Triggers de validação de faixa de preço e atualização automática de updated_at
    cur.execute(
        """
        SELECT trigger_name
        FROM information_schema.triggers
        WHERE trigger_schema = 'public'
        """
    )
    triggers = {row[0] for row in cur.fetchall()}
    assert "trg_price_tiers_no_overlap" in triggers
    assert "trg_sale_orders_updated_at" in triggers
    assert "trg_products_updated_at" in triggers
