"""Helpers genéricos de serialização para uso em auditoria (JSONB) e respostas."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import inspect


def _json_safe(value: Any) -> Any:
    """Converte tipos Python/PostgreSQL para formatos nativos compatíveis com JSON."""
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    return value


def model_to_dict(instance: Any, exclude: set[str] | None = None) -> dict[str, Any]:
    """Serializa qualquer instância de modelo SQLAlchemy para dict pronto para JSONB.

    Campos sensíveis como `password_hash` são omitidos por padrão para nunca
    vazarem nos registros de `AuditLog`.
    """
    hidden = {"password_hash"} | (exclude or set())
    mapper = inspect(type(instance))
    return {
        col.key: _json_safe(getattr(instance, col.key))
        for col in mapper.column_attrs
        if col.key not in hidden
    }
