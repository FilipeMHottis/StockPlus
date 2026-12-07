"""Schemas de Catálogo, Faixas de Preço, Tags e Produtos."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMBaseModel


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int = 0


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    display_order: int | None = None
    active: bool | None = None


class CategoryRead(ORMBaseModel):
    id: UUID
    name: str
    description: str | None
    color: str | None
    icon: str | None
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class PriceTierCreate(BaseModel):
    minimum_quantity: int = Field(..., ge=1)
    maximum_quantity: int | None = Field(default=None, ge=1)
    display_order: int = 0

    @model_validator(mode="after")
    def validate_bounds(self) -> "PriceTierCreate":
        if self.maximum_quantity is not None and self.maximum_quantity < self.minimum_quantity:
            raise ValueError("maximum_quantity deve ser maior ou igual a minimum_quantity.")
        return self


class PriceTierUpdate(BaseModel):
    minimum_quantity: int | None = Field(default=None, ge=1)
    maximum_quantity: int | None = Field(default=None, ge=1)
    display_order: int | None = None
    active: bool | None = None


class PriceTierRead(ORMBaseModel):
    id: UUID
    minimum_quantity: int
    maximum_quantity: int | None
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class CategoryPriceCreate(BaseModel):
    category_id: UUID
    price_tier_id: UUID
    price: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2)


class CategoryPriceUpdate(BaseModel):
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    active: bool | None = None


class CategoryPriceRead(ORMBaseModel):
    id: UUID
    category_id: UUID
    price_tier_id: UUID
    price: Decimal
    active: bool
    created_at: datetime
    updated_at: datetime


class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: str | None = None


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = None
    active: bool | None = None


class TagRead(ORMBaseModel):
    id: UUID
    name: str
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime


class ProductCreate(BaseModel):
    category_id: UUID
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None
    barcode: str | None = Field(default=None, max_length=100)
    unit_cost: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    image: str | None = None
    display_order: int = 0
    tag_ids: list[UUID] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    category_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    barcode: str | None = Field(default=None, max_length=100)
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    image: str | None = None
    display_order: int | None = None
    active: bool | None = None
    tag_ids: list[UUID] | None = None


class ProductRead(ORMBaseModel):
    id: UUID
    category_id: UUID
    name: str
    description: str | None
    barcode: str | None
    unit_cost: Decimal
    stock_quantity: int
    image: str | None
    display_order: int
    active: bool
    created_at: datetime
    updated_at: datetime
    tags: list[TagRead] = Field(default_factory=list)
