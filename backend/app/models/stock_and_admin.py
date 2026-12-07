"""Modelos ORM de Estoque, Usuários, Configurações Globais e Auditoria."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import (
    AuditAction,
    MovementType,
    SettingValueType,
    UserRole,
    audit_action_pg,
    movement_type_pg,
    setting_value_type_pg,
    user_role_pg,
)
from app.models.mixins import CreatedAtMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Product
    from app.models.sales import SaleOrder


class StockMovementReason(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Motivos de movimentação de estoque (`ENTRY` ou `EXIT`)."""

    __tablename__ = "stock_movement_reasons"

    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    movement_type: Mapped[MovementType] = mapped_column(movement_type_pg, nullable=False)
    affects_stock: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))


class StockMovement(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Registro imutável de entrada ou saída de estoque."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="chk_stock_movements_quantity"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    stock_movement_reason_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("stock_movement_reasons.id", ondelete="RESTRICT"), nullable=False
    )
    sale_order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sale_orders.id", ondelete="RESTRICT"), nullable=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped["Product"] = relationship()
    user: Mapped["User"] = relationship()
    reason: Mapped["StockMovementReason"] = relationship()
    sale_order: Mapped["SaleOrder | None"] = relationship(back_populates="stock_movements")


class User(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Usuário operador/gerente/administrador do sistema."""

    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    username: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[UserRole] = mapped_column(user_role_pg, nullable=False)

    orders: Mapped[list["SaleOrder"]] = relationship(back_populates="user")


class Setting(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Configurações globais editáveis sem alteração de código-fonte."""

    __tablename__ = "settings"
    __table_args__ = (
        UniqueConstraint("category", "key", name="uq_settings_category_key"),
    )

    category: Mapped[str] = mapped_column(String(80), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    value_type: Mapped[SettingValueType] = mapped_column(setting_value_type_pg, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    editable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))


class AuditLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Registro imutável de auditoria para rastreabilidade (`old_data` / `new_data`)."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "(action = 'INSERT' AND old_data IS NULL AND new_data IS NOT NULL) "
            "OR (action = 'UPDATE' AND new_data IS NOT NULL) "
            "OR (action = 'DELETE' AND old_data IS NOT NULL AND new_data IS NULL)",
            name="chk_audit_logs_action_data",
        ),
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    table_name: Mapped[str] = mapped_column(String(100), nullable=False)
    record_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[AuditAction] = mapped_column(audit_action_pg, nullable=False)
    old_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    new_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)

    user: Mapped["User | None"] = relationship()
