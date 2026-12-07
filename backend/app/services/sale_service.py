"""Serviço de vendas: precificação dinâmica por faixa, pagamento múltiplo, baixa e estorno."""

from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.serializers import model_to_dict
from app.models.catalog import CategoryPrice, PriceTier, Product
from app.models.enums import AuditAction
from app.models.sales import Customer, OrderItem, OrderStatus, PaymentMethod, SaleOrder, SaleOrderPayment
from app.models.stock_and_admin import StockMovementReason, User
from app.schemas.sales import (
    SaleItemInput,
    SaleOrderCreate,
    SaleSimulateRequest,
    SaleSimulateResponse,
    SaleSimulatedItem,
)
from app.services.audit_service import audit_model_change
from app.services.stock_service import apply_stock_movement


def _money(value: Decimal) -> Decimal:
    """Padroniza arredondamento financeiro em 2 casas decimais."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _get_status_by_name(db: Session, name: str) -> OrderStatus:
    order_status = db.scalar(select(OrderStatus).where(OrderStatus.name == name, OrderStatus.active.is_(True)))
    if order_status is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Status de pedido obrigatório '{name}' não cadastrado no banco.",
        )
    return order_status


def _get_reason_by_name(db: Session, name: str) -> StockMovementReason:
    reason = db.scalar(
        select(StockMovementReason).where(
            StockMovementReason.name == name,
            StockMovementReason.active.is_(True),
        )
    )
    if reason is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Motivo de estoque obrigatório '{name}' não cadastrado no banco.",
        )
    return reason


def _resolve_price_tier(db: Session, total_quantity: int) -> PriceTier:
    """Descobre a faixa de preço ativa correspondente à quantidade total do pedido."""
    tier = db.scalar(
        select(PriceTier).where(
            PriceTier.active.is_(True),
            PriceTier.minimum_quantity <= total_quantity,
            (PriceTier.maximum_quantity.is_(None)) | (PriceTier.maximum_quantity >= total_quantity),
        )
    )
    if tier is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Nenhuma faixa de preço ativa encontrada para {total_quantity} unidades.",
        )
    return tier


def _aggregate_items(items: list[SaleItemInput]) -> list[tuple[UUID, int]]:
    """Agrupa produtos repetidos no carrinho e ordena por UUID para evitar deadlocks."""
    grouped: dict[UUID, int] = {}
    for item in items:
        grouped[item.product_id] = grouped.get(item.product_id, 0) + item.quantity
    return sorted(grouped.items(), key=lambda pair: str(pair[0]))


def _resolve_priced_items(
    db: Session,
    items: list[SaleItemInput],
    *,
    lock_products: bool,
) -> tuple[int, PriceTier, list[dict], Decimal]:
    """Calcula preços unitários e subtotais dos itens com base na quantidade total."""
    aggregated = _aggregate_items(items)
    total_quantity = sum(qty for _, qty in aggregated)
    tier = _resolve_price_tier(db, total_quantity)

    resolved: list[dict] = []
    subtotal = Decimal("0.00")

    for product_id, qty in aggregated:
        stmt = select(Product).where(Product.id == product_id, Product.active.is_(True))
        if lock_products:
            stmt = stmt.with_for_update()
        product = db.scalar(stmt)
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Produto '{product_id}' não encontrado ou inativo.",
            )

        category_price = db.scalar(
            select(CategoryPrice).where(
                CategoryPrice.category_id == product.category_id,
                CategoryPrice.price_tier_id == tier.id,
                CategoryPrice.active.is_(True),
            )
        )
        if category_price is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Preço não configurado para a categoria do produto '{product.name}' "
                    f"na faixa {tier.minimum_quantity}+."
                ),
            )

        unit_price = _money(category_price.price)
        item_subtotal = _money(unit_price * qty)
        subtotal += item_subtotal
        resolved.append(
            {
                "product": product,
                "quantity": qty,
                "unit_price": unit_price,
                "subtotal": item_subtotal,
            }
        )

    return total_quantity, tier, resolved, _money(subtotal)


def simulate_sale_prices(db: Session, payload: SaleSimulateRequest) -> SaleSimulateResponse:
    """Simula os valores do carrinho sem gravar nada no banco (útil para o PDV Flutter)."""
    total_quantity, tier, resolved, subtotal = _resolve_priced_items(
        db, payload.items, lock_products=False
    )
    total_amount = _money(subtotal - payload.discount + payload.surcharge)
    if total_amount < Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O desconto não pode resultar em valor total negativo.",
        )

    return SaleSimulateResponse(
        total_quantity=total_quantity,
        price_tier_id=tier.id,
        subtotal=subtotal,
        discount=_money(payload.discount),
        surcharge=_money(payload.surcharge),
        total_amount=total_amount,
        items=[
            SaleSimulatedItem(
                product_id=entry["product"].id,
                product_name=entry["product"].name,
                category_id=entry["product"].category_id,
                price_tier_id=tier.id,
                quantity=entry["quantity"],
                unit_price=entry["unit_price"],
                subtotal=entry["subtotal"],
            )
            for entry in resolved
        ],
    )


def create_sale_order(db: Session, payload: SaleOrderCreate, current_user: User) -> SaleOrder:
    """Cria uma venda completa em transação única (cliente opcional + múltiplos pagamentos)."""
    try:
        if payload.customer_id is not None:
            customer = db.get(Customer, payload.customer_id)
            if customer is None or not customer.active:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Cliente não encontrado ou inativo.",
                )

        total_quantity, tier, resolved_items, subtotal = _resolve_priced_items(
            db, payload.items, lock_products=payload.finalize
        )
        discount = _money(payload.discount)
        surcharge = _money(payload.surcharge)
        total_amount = _money(subtotal - discount + surcharge)
        if total_amount < Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="O desconto não pode superar o subtotal mais acréscimos.",
            )

        # Valida pagamentos múltiplos quando a venda é finalizada
        total_paid = sum((_money(p.amount) for p in payload.payments), Decimal("0.00"))
        if payload.finalize:
            if not payload.payments:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Informe ao menos uma forma de pagamento para finalizar a venda.",
                )
            if total_paid != total_amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"A soma dos pagamentos (R$ {total_paid}) deve ser igual ao "
                        f"total da venda (R$ {total_amount})."
                    ),
                )
        elif total_paid > total_amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A soma dos pagamentos não pode exceder o valor total do pedido.",
            )

        status_obj = _get_status_by_name(db, "Finished" if payload.finalize else "Open")

        # Resolve métodos de pagamento e congela taxas históricas
        payment_models: list[SaleOrderPayment] = []
        total_fee_amount = Decimal("0.00")
        for pay in payload.payments:
            pm = db.get(PaymentMethod, pay.payment_method_id)
            if pm is None or not pm.active:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Forma de pagamento '{pay.payment_method_id}' não encontrada ou inativa.",
                )
            amount = _money(pay.amount)
            fee_amount = _money((amount * pm.percentage_fee / Decimal("100")) + pm.fixed_fee)
            net_amount = _money(amount - fee_amount)
            total_fee_amount += fee_amount
            payment_models.append(
                SaleOrderPayment(
                    payment_method_id=pm.id,
                    amount=amount,
                    percentage_fee=pm.percentage_fee,
                    fixed_fee=pm.fixed_fee,
                    fee_amount=fee_amount,
                    net_amount=net_amount,
                    settlement_days=pm.settlement_days,
                )
            )

        order = SaleOrder(
            customer_id=payload.customer_id,
            user_id=current_user.id,
            order_status_id=status_obj.id,
            total_quantity=total_quantity,
            subtotal=subtotal,
            discount=discount,
            surcharge=surcharge,
            total_amount=total_amount,
            total_fee_amount=_money(total_fee_amount),
            notes=payload.notes,
        )
        db.add(order)
        db.flush()

        for entry in resolved_items:
            product: Product = entry["product"]
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    category_id=product.category_id,
                    price_tier_id=tier.id,
                    quantity=entry["quantity"],
                    unit_cost=product.unit_cost,
                    unit_price=entry["unit_price"],
                    subtotal=entry["subtotal"],
                )
            )

        for payment_model in payment_models:
            payment_model.order_id = order.id
            db.add(payment_model)

        # Baixa atômica de estoque apenas para vendas finalizadas
        if payload.finalize:
            sale_reason = _get_reason_by_name(db, "Sale")
            for entry in resolved_items:
                apply_stock_movement(
                    db,
                    product_id=entry["product"].id,
                    user_id=current_user.id,
                    reason_id=sale_reason.id,
                    quantity=entry["quantity"],
                    sale_order_id=order.id,
                    notes="Baixa automática de venda",
                )

        db.flush()
        audit_model_change(
            db,
            user_id=current_user.id,
            instance=order,
            action=AuditAction.INSERT,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_sale_order_or_404(db, order.id)


def get_sale_order_or_404(db: Session, order_id: UUID) -> SaleOrder:
    """Carrega pedido com itens e pagamentos ou retorna 404."""
    order = db.scalar(
        select(SaleOrder)
        .options(selectinload(SaleOrder.items), selectinload(SaleOrder.payments))
        .where(SaleOrder.id == order_id)
    )
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venda não encontrada.",
        )
    return order


def cancel_sale_order(
    db: Session,
    order_id: UUID,
    current_user: User,
    notes: str | None = None,
) -> SaleOrder:
    """Cancela a venda e estorna estoque automaticamente caso já estivesse finalizada."""
    try:
        order = db.scalar(
            select(SaleOrder)
            .options(selectinload(SaleOrder.items), selectinload(SaleOrder.order_status))
            .where(SaleOrder.id == order_id)
            .with_for_update()
        )
        if order is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venda não encontrada.")

        if order.order_status.name == "Cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esta venda já está cancelada.",
            )

        old_data = model_to_dict(order)
        was_finished = order.order_status.name == "Finished"
        cancelled_status = _get_status_by_name(db, "Cancelled")
        order.order_status_id = cancelled_status.id
        if notes:
            order.notes = f"{order.notes} | Cancelamento: {notes}" if order.notes else f"Cancelamento: {notes}"

        if was_finished:
            cancel_reason = _get_reason_by_name(db, "Order Cancellation")
            for item in sorted(order.items, key=lambda i: str(i.product_id)):
                apply_stock_movement(
                    db,
                    product_id=item.product_id,
                    user_id=current_user.id,
                    reason_id=cancel_reason.id,
                    quantity=item.quantity,
                    sale_order_id=order.id,
                    notes=notes or "Estorno automático por cancelamento de venda",
                )

        db.flush()
        audit_model_change(
            db,
            user_id=current_user.id,
            instance=order,
            action=AuditAction.UPDATE,
            old_data=old_data,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_sale_order_or_404(db, order_id)
