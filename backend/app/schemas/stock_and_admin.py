"""Schemas de Estoque, Configurações Globais e Auditoria."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AuditAction, MovementType, SettingValueType
from app.schemas.common import ORMBaseModel


class StockMovementReasonCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    movement_type: MovementType
    affects_stock: bool = True
    display_order: int = 0


class StockMovementReasonUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    movement_type: MovementType | None = None
    affects_stock: bool | None = None
    display_order: int | None = None
    active: bool | None = None


class StockMovementReasonRead(ORMBaseModel):
    id: UUID
    name: str
    movement_type: MovementType
    affects_stock: bool
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class StockMovementCreate(BaseModel):
    product_id: UUID
    stock_movement_reason_id: UUID
    quantity: int = Field(..., gt=0)
    notes: str | None = None


class StockMovementRead(ORMBaseModel):
    id: UUID
    product_id: UUID
    user_id: UUID
    stock_movement_reason_id: UUID
    sale_order_id: UUID | None
    quantity: int
    notes: str | None
    created_at: datetime


class SettingCreate(BaseModel):
    category: str = Field(..., min_length=1, max_length=80)
    key: str = Field(..., min_length=1, max_length=100)
    value: str
    value_type: SettingValueType = SettingValueType.STRING
    description: str | None = None
    editable: bool = True


class SettingUpdate(BaseModel):
    value: str | None = None
    description: str | None = None
    editable: bool | None = None


class SettingRead(ORMBaseModel):
    id: UUID
    category: str
    key: str
    value: str
    value_type: SettingValueType
    description: str | None
    editable: bool
    created_at: datetime
    updated_at: datetime


class AuditLogRead(ORMBaseModel):
    id: UUID
    user_id: UUID | None
    table_name: str
    record_id: UUID
    action: AuditAction
    old_data: dict[str, Any] | None
    new_data: dict[str, Any] | None
    created_at: datetime
