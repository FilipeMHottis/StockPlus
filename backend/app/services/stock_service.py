"""Serviço atômico e reutilizável para movimentações e saldo de estoque."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.models.catalog import Product
from app.models.enums import MovementType
from app.models.stock_and_admin import Setting, StockMovement, StockMovementReason


def is_negative_stock_allowed(db: Session) -> bool:
    """Consulta a tabela `settings` (`sales.allow_negative_stock`) com fallback no `.env`."""
    setting = db.scalar(
        select(Setting).where(
            Setting.category == "sales",
            Setting.key == "allow_negative_stock",
        )
    )
    if setting is None:
        return app_settings.ALLOW_NEGATIVE_STOCK_DEFAULT
    return setting.value.strip().lower() in {"1", "true", "yes", "sim"}


def apply_stock_movement(
    db: Session,
    *,
    product_id: UUID,
    user_id: UUID,
    reason_id: UUID,
    quantity: int,
    sale_order_id: UUID | None = None,
    notes: str | None = None,
    allow_negative_override: bool | None = None,
) -> StockMovement:
    """Atualiza `products.stock_quantity` com lock (`FOR UPDATE`) e cria `StockMovement`.

    Não realiza `commit()` por conta própria, permitindo participar de transações maiores
    (como fechamento ou cancelamento de venda com múltiplos itens).
    """
    if quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A quantidade da movimentação deve ser maior que zero.",
        )

    product = db.scalar(select(Product).where(Product.id == product_id).with_for_update())
    if product is None or not product.active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado ou inativo.",
        )

    reason = db.get(StockMovementReason, reason_id)
    if reason is None or not reason.active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Motivo de movimentação de estoque não encontrado ou inativo.",
        )

    if reason.affects_stock:
        if reason.movement_type == MovementType.ENTRY:
            product.stock_quantity += quantity
        else:
            allow_negative = (
                allow_negative_override
                if allow_negative_override is not None
                else is_negative_stock_allowed(db)
            )
            if not allow_negative and product.stock_quantity < quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Estoque insuficiente para '{product.name}': "
                        f"disponível={product.stock_quantity}, solicitado={quantity}."
                    ),
                )
            product.stock_quantity -= quantity

    movement = StockMovement(
        product_id=product.id,
        user_id=user_id,
        stock_movement_reason_id=reason.id,
        sale_order_id=sale_order_id,
        quantity=quantity,
        notes=notes,
    )
    db.add(movement)
    db.flush()
    return movement
