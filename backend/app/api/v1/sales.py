"""Endpoints de Vendas: simulação de preços, registro completo e cancelamento."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.enums import UserRole
from app.models.sales import SaleOrder
from app.models.stock_and_admin import User
from app.schemas.common import PaginatedResponse
from app.schemas.sales import (
    SaleOrderCancelRequest,
    SaleOrderCreate,
    SaleOrderRead,
    SaleSimulateRequest,
    SaleSimulateResponse,
)
from app.services.sale_service import (
    cancel_sale_order,
    create_sale_order,
    get_sale_order_or_404,
    simulate_sale_prices,
)

router = APIRouter(prefix="/sales", tags=["Vendas"])


@router.post(
    "/simulate",
    response_model=SaleSimulateResponse,
    summary="Simular preços do carrinho pela faixa de quantidade total",
)
def simulate_sale(
    payload: SaleSimulateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SaleSimulateResponse:
    """Permite ao app Flutter pré-calcular o valor total antes de finalizar a venda."""
    return simulate_sale_prices(db, payload)


@router.get("", response_model=PaginatedResponse[SaleOrderRead], summary="Listar vendas")
def list_sales(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    customer_id: UUID | None = Query(default=None),
    order_status_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(SaleOrder).options(selectinload(SaleOrder.items), selectinload(SaleOrder.payments))
    if customer_id is not None:
        stmt = stmt.where(SaleOrder.customer_id == customer_id)
    if order_status_id is not None:
        stmt = stmt.where(SaleOrder.order_status_id == order_status_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(
        db.scalars(stmt.order_by(SaleOrder.created_at.desc()).offset(skip).limit(limit)).all()
    )
    return {"total": total, "skip": skip, "limit": limit, "items": items}


@router.get("/{order_id}", response_model=SaleOrderRead, summary="Detalhar venda")
def get_sale(
    order_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SaleOrder:
    return get_sale_order_or_404(db, order_id)


@router.post(
    "",
    response_model=SaleOrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar venda (cliente opcional + pagamento múltiplo)",
)
def create_sale(
    payload: SaleOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SaleOrder:
    return create_sale_order(db, payload, current_user)


@router.post(
    "/{order_id}/cancel",
    response_model=SaleOrderRead,
    summary="Cancelar venda e estornar estoque",
)
def cancel_sale(
    order_id: UUID,
    payload: SaleOrderCancelRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> SaleOrder:
    return cancel_sale_order(db, order_id, current_user, notes=payload.notes if payload else None)
