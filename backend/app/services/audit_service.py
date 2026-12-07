"""Serviço reutilizável de registro de auditoria (`audit_logs`)."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.serializers import model_to_dict
from app.models.enums import AuditAction
from app.models.stock_and_admin import AuditLog


def record_audit(
    db: Session,
    *,
    user_id: UUID | None,
    table_name: str,
    record_id: UUID,
    action: AuditAction,
    old_data: dict[str, Any] | None = None,
    new_data: dict[str, Any] | None = None,
) -> AuditLog:
    """Grava uma entrada imutável na tabela `audit_logs` dentro da transação atual."""
    entry = AuditLog(
        user_id=user_id,
        table_name=table_name,
        record_id=record_id,
        action=action,
        old_data=old_data,
        new_data=new_data,
    )
    db.add(entry)
    return entry


def audit_model_change(
    db: Session,
    *,
    user_id: UUID | None,
    instance: Any,
    action: AuditAction,
    old_data: dict[str, Any] | None = None,
) -> AuditLog:
    """Atalho que serializa automaticamente uma instância SQLAlchemy para `AuditLog`."""
    new_data = None if action == AuditAction.DELETE else model_to_dict(instance)
    return record_audit(
        db,
        user_id=user_id,
        table_name=instance.__tablename__,
        record_id=instance.id,
        action=action,
        old_data=old_data,
        new_data=new_data,
    )
