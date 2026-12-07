"""Exporta todos os modelos ORM para descoberta automática pelo Alembic e SQLAlchemy."""

from app.models.catalog import Category, CategoryPrice, PriceTier, Product, ProductTag, Tag
from app.models.enums import AuditAction, MovementType, SettingValueType, UserRole
from app.models.sales import Customer, OrderItem, OrderStatus, PaymentMethod, SaleOrder, SaleOrderPayment
from app.models.stock_and_admin import AuditLog, Setting, StockMovement, StockMovementReason, User

__all__ = [
    "AuditAction",
    "AuditLog",
    "Category",
    "CategoryPrice",
    "Customer",
    "MovementType",
    "OrderItem",
    "OrderStatus",
    "PaymentMethod",
    "PriceTier",
    "Product",
    "ProductTag",
    "SaleOrder",
    "SaleOrderPayment",
    "Setting",
    "SettingValueType",
    "StockMovement",
    "StockMovementReason",
    "Tag",
    "User",
    "UserRole",
]
