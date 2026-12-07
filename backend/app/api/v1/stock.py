"""Endpoints de Movimentações de Estoque (entradas, perdas, ajustes)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.enums import AuditAction, UserRole
from app.models.stock_and_admin import StockMovement, User
from app.schemas.common import PaginatedResponse
from app.schemas.stock_and_admin import StockMovementCreate, StockMovementRead
from app.services.audit_service import audit_model_change
from app.services.stock_service import apply_stock_movement

router = APIRouter(prefix="/stock", tags=["Estoque"])


@router.get(
    "/movements",
    response_model=PaginatedResponse[StockMovementRead],
    summary="Listar histórico de movimentações de estoque",
)
def list_movements(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    product_id: UUID | None = Query(default=None),
    sale_order_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(StockMovement)
    if product_id is not None:
        stmt = stmt.where(StockMovement.product_id == product_id)
    if sale_order_id is not None:
        stmt = stmt.where(StockMovement.sale_order_id == sale_order_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(
        db.scalars(stmt.order_by(StockMovement.created_at.desc()).offset(skip).limit(limit)).all()
    )
    return {"total": total, "skip": skip, "limit": limit, "items": items}


@router.post(
    "/movements",
    response_model=StockMovementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar movimentação manual de estoque (Produção, Perda, Ajuste, etc.)",
)
def create_movement(
    payload: StockMovementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> StockMovement:
    try:
        movement = apply_stock_movement(
            db,
            product_id=payload.product_id,
            user_id=current_user.id,
            reason_id=payload.stock_movement_reason_id,
            quantity=payload.quantity,
            notes=payload.notes,
        )
        audit_model_change(db, user_id=current_user.id, instance=movement, action=AuditAction.INSERT)
        db.commit()
        db.refresh(movement)
        return movement
    except Exception:
        db.rollback()
        raise
