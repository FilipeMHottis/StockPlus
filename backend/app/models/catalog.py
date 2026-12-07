"""Modelos ORM do domínio de Catálogo e Precificação (`categories`, `price_tiers`, `products`, `tags`)."""

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import CreatedAtMixin, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Category(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Categoria comercial de produtos (ex.: Tradicional, Gourmet)."""

    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))

    products: Mapped[list["Product"]] = relationship(back_populates="category")
    category_prices: Mapped[list["CategoryPrice"]] = relationship(back_populates="category")


class PriceTier(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Faixa de quantidade total da venda que define o preço aplicado."""

    __tablename__ = "price_tiers"
    __table_args__ = (
        CheckConstraint("minimum_quantity >= 1", name="chk_price_tiers_min_qty"),
        CheckConstraint(
            "maximum_quantity IS NULL OR maximum_quantity >= minimum_quantity",
            name="chk_price_tiers_max_qty",
        ),
        Index(
            "uq_price_tiers_active_open_max",
            text("(1)"),
            unique=True,
            postgresql_where=text("active = true AND maximum_quantity IS NULL"),
        ),
    )

    minimum_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    maximum_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))

    category_prices: Mapped[list["CategoryPrice"]] = relationship(back_populates="price_tier")


class CategoryPrice(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Tabela de preço unitário por combinação única `(category_id, price_tier_id)`."""

    __tablename__ = "category_prices"
    __table_args__ = (
        UniqueConstraint("category_id", "price_tier_id", name="uq_category_prices_category_tier"),
        CheckConstraint("price >= 0", name="chk_category_prices_price"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    price_tier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("price_tiers.id", ondelete="RESTRICT"), nullable=False
    )
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    category: Mapped["Category"] = relationship(back_populates="category_prices")
    price_tier: Mapped["PriceTier"] = relationship(back_populates="category_prices")


class Tag(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Palavra-chave para organização e filtro de produtos."""

    __tablename__ = "tags"

    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    products: Mapped[list["Product"]] = relationship(secondary="product_tags", back_populates="tags")


class ProductTag(CreatedAtMixin, Base):
    """Tabela associativa N:N entre `Product` e `Tag`."""

    __tablename__ = "product_tags"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    )


class Product(UUIDPrimaryKeyMixin, SoftDeleteMixin, TimestampMixin, Base):
    """Produto/sabor vendido. O preço de venda fica em `CategoryPrice`."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("unit_cost >= 0", name="chk_products_unit_cost"),
        Index(
            "uq_products_barcode",
            "barcode",
            unique=True,
            postgresql_where=text("barcode IS NOT NULL"),
        ),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    barcode: Mapped[str | None] = mapped_column(String(100), nullable=True)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default=text("0"))
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    image: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))

    category: Mapped["Category"] = relationship(back_populates="products")
    tags: Mapped[list["Tag"]] = relationship(secondary="product_tags", back_populates="products")
