"""Schemas de Clientes, Métodos de Pagamento, Status e Vendas (com pagamento múltiplo)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseModel


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=150)
    notes: str | None = None
    document: str | None = Field(default=None, max_length=30)


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=150)
    notes: str | None = None
    document: str | None = Field(default=None, max_length=30)
    active: bool | None = None


class CustomerRead(ORMBaseModel):
    id: UUID
    name: str
    phone: str | None
    email: str | None
    notes: str | None
    document: str | None
    active: bool
    created_at: datetime
    updated_at: datetime


class PaymentMethodCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    percentage_fee: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=5, decimal_places=2)
    fixed_fee: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    settlement_days: int = Field(default=0, ge=0)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int = 0


class PaymentMethodUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    percentage_fee: Decimal | None = Field(default=None, ge=0, max_digits=5, decimal_places=2)
    fixed_fee: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    settlement_days: int | None = Field(default=None, ge=0)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int | None = None
    active: bool | None = None


class PaymentMethodRead(ORMBaseModel):
    id: UUID
    name: str
    percentage_fee: Decimal
    fixed_fee: Decimal
    settlement_days: int
    color: str | None
    icon: str | None
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class OrderStatusCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int = 0


class OrderStatusUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int | None = None
    active: bool | None = None


class OrderStatusRead(ORMBaseModel):
    id: UUID
    name: str
    color: str | None
    icon: str | None
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class SaleItemInput(BaseModel):
    """Item informado pelo cliente/PDV ao montar ou simular uma venda."""

    product_id: UUID
    quantity: int = Field(..., gt=0)


class SalePaymentInput(BaseModel):
    """Parcela de pagamento informada no fechamento (suporta múltiplos métodos)."""

    payment_method_id: UUID
    amount: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)


class SaleSimulateRequest(BaseModel):
    """Payload para pré-visualizar preços calculados no carrinho antes de salvar."""

    items: list[SaleItemInput] = Field(..., min_length=1)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    surcharge: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)


class SaleSimulatedItem(BaseModel):
    product_id: UUID
    product_name: str
    category_id: UUID
    price_tier_id: UUID
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class SaleSimulateResponse(BaseModel):
    total_quantity: int
    price_tier_id: UUID
    subtotal: Decimal
    discount: Decimal
    surcharge: Decimal
    total_amount: Decimal
    items: list[SaleSimulatedItem]


class SaleOrderCreate(BaseModel):
    """Payload de criação de venda (`customer_id` opcional para agilidade no balcão)."""

    customer_id: UUID | None = None
    items: list[SaleItemInput] = Field(..., min_length=1)
    payments: list[SalePaymentInput] = Field(default_factory=list)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    surcharge: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    notes: str | None = None
    finalize: bool = Field(
        default=True,
        description="Se true, cria como Finished, exige pagamentos completos e baixa estoque.",
    )


class SaleOrderCancelRequest(BaseModel):
    notes: str | None = Field(default=None, description="Motivo opcional do cancelamento.")


class OrderItemRead(ORMBaseModel):
    id: UUID
    product_id: UUID
    category_id: UUID
    price_tier_id: UUID
    quantity: int
    unit_cost: Decimal
    unit_price: Decimal
    subtotal: Decimal
    created_at: datetime


class SaleOrderPaymentRead(ORMBaseModel):
    id: UUID
    payment_method_id: UUID
    amount: Decimal
    percentage_fee: Decimal
    fixed_fee: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    settlement_days: int
    created_at: datetime


class SaleOrderRead(ORMBaseModel):
    id: UUID
    customer_id: UUID | None
    user_id: UUID
    order_status_id: UUID
    total_quantity: int
    subtotal: Decimal
    discount: Decimal
    surcharge: Decimal
    total_amount: Decimal
    total_fee_amount: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead] = Field(default_factory=list)
    payments: list[SaleOrderPaymentRead] = Field(default_factory=list)
