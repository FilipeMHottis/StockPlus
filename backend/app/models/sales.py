"""Modelos ORM do domínio de Clientes, Pagamentos e Vendas."""

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import CreatedAtMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Category, PriceTier, Product
    from app.models.stock_and_admin import StockMovement, User


class Customer(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Cliente cadastrado (opcional nas vendas rápidas de balcão)."""

    __tablename__ = "customers"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    document: Mapped[str | None] = mapped_column(String(30), nullable=True)

    orders: Mapped[list["SaleOrder"]] = relationship(back_populates="customer")


class PaymentMethod(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Forma de pagamento configurável com taxa percentual, fixa e prazo."""

    __tablename__ = "payment_methods"
    __table_args__ = (
        CheckConstraint("percentage_fee >= 0", name="chk_payment_methods_pct_fee"),
        CheckConstraint("fixed_fee >= 0", name="chk_payment_methods_fixed_fee"),
        CheckConstraint("settlement_days >= 0", name="chk_payment_methods_settlement_days"),
    )

    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    percentage_fee: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    fixed_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    settlement_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))


class OrderStatus(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Status do ciclo de vida do pedido (`Open`, `Finished`, `Cancelled`)."""

    __tablename__ = "order_statuses"

    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))


class SaleOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Pedido de venda. Suporta cliente opcional e múltiplos pagamentos."""

    __tablename__ = "sale_orders"
    __table_args__ = (
        CheckConstraint("total_quantity > 0", name="chk_sale_orders_total_qty"),
        CheckConstraint("subtotal >= 0", name="chk_sale_orders_subtotal"),
        CheckConstraint("discount >= 0", name="chk_sale_orders_discount"),
        CheckConstraint("surcharge >= 0", name="chk_sale_orders_surcharge"),
        CheckConstraint("total_amount >= 0", name="chk_sale_orders_total_amount_non_neg"),
        CheckConstraint("total_fee_amount >= 0", name="chk_sale_orders_total_fee"),
        CheckConstraint(
            "total_amount = subtotal - discount + surcharge",
            name="chk_sale_orders_total_amount",
        ),
    )

    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="RESTRICT"), nullable=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    order_status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("order_statuses.id", ondelete="RESTRICT"), nullable=False
    )
    total_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    surcharge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_fee_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    customer: Mapped["Customer | None"] = relationship(back_populates="orders")
    user: Mapped["User"] = relationship(back_populates="orders")
    order_status: Mapped["OrderStatus"] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    payments: Mapped[list["SaleOrderPayment"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    stock_movements: Mapped[list["StockMovement"]] = relationship(back_populates="sale_order")


class SaleOrderPayment(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Parcela de pagamento da venda com snapshot histórico de taxas."""

    __tablename__ = "sale_order_payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="chk_sale_order_payments_amount"),
        CheckConstraint("percentage_fee >= 0", name="chk_sale_order_payments_pct_fee"),
        CheckConstraint("fixed_fee >= 0", name="chk_sale_order_payments_fixed_fee"),
        CheckConstraint("fee_amount >= 0", name="chk_sale_order_payments_fee_amount"),
        CheckConstraint("settlement_days >= 0", name="chk_sale_order_payments_settlement_days"),
        CheckConstraint("net_amount = amount - fee_amount", name="chk_sale_order_payments_net_amount"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sale_orders.id", ondelete="CASCADE"), nullable=False
    )
    payment_method_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payment_methods.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    percentage_fee: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    fixed_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    net_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    settlement_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))

    order: Mapped["SaleOrder"] = relationship(back_populates="payments")
    payment_method: Mapped["PaymentMethod"] = relationship()


class OrderItem(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Item vendido com snapshots de categoria, faixa de preço, custo e preço unitário."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="chk_order_items_quantity"),
        CheckConstraint("unit_cost >= 0", name="chk_order_items_unit_cost"),
        CheckConstraint("unit_price >= 0", name="chk_order_items_unit_price"),
        CheckConstraint("subtotal >= 0", name="chk_order_items_subtotal_non_neg"),
        CheckConstraint("subtotal = quantity * unit_price", name="chk_order_items_subtotal"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sale_orders.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    price_tier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("price_tiers.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    order: Mapped["SaleOrder"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()
    category: Mapped["Category"] = relationship()
    price_tier: Mapped["PriceTier"] = relationship()
