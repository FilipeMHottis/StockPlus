"""Endpoint somente leitura para consulta ao histórico de auditoria (`audit_logs`)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.enums import UserRole
from app.models.stock_and_admin import AuditLog, User
from app.schemas.common import PaginatedResponse
from app.schemas.stock_and_admin import AuditLogRead

router = APIRouter(prefix="/audit-logs", tags=["Auditoria"])


@router.get(
    "",
    response_model=PaginatedResponse[AuditLogRead],
    summary="Consultar logs de auditoria (ADMIN / MANAGER)",
)
def list_audit_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    table_name: str | None = Query(default=None),
    record_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
):
    stmt = select(AuditLog)
    if table_name is not None:
        stmt = stmt.where(AuditLog.table_name == table_name)
    if record_id is not None:
        stmt = stmt.where(AuditLog.record_id == record_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(
        db.scalars(stmt.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)).all()
    )
    return {"total": total, "skip": skip, "limit": limit, "items": items}
