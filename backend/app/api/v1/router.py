"""Agregador central de rotas `/api/v1` reutilizando `build_crud_router`."""

from fastapi import APIRouter

from app.api.crud_router import build_crud_router
from app.api.v1 import audit, auth, products, sales, stock
from app.models.catalog import Category, CategoryPrice, PriceTier, Tag
from app.models.enums import UserRole
from app.models.sales import Customer, OrderStatus, PaymentMethod
from app.models.stock_and_admin import Setting, StockMovementReason
from app.schemas.catalog import (
    CategoryCreate,
    CategoryPriceCreate,
    CategoryPriceRead,
    CategoryPriceUpdate,
    CategoryRead,
    CategoryUpdate,
    PriceTierCreate,
    PriceTierRead,
    PriceTierUpdate,
    TagCreate,
    TagRead,
    TagUpdate,
)
from app.schemas.sales import (
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
    OrderStatusCreate,
    OrderStatusRead,
    OrderStatusUpdate,
    PaymentMethodCreate,
    PaymentMethodRead,
    PaymentMethodUpdate,
)
from app.schemas.stock_and_admin import (
    SettingCreate,
    SettingRead,
    SettingUpdate,
    StockMovementReasonCreate,
    StockMovementReasonRead,
    StockMovementReasonUpdate,
)

api_router = APIRouter(prefix="/api/v1")

# Rotas especializadas (lógica de negócio / segurança própria)
api_router.include_router(auth.router)
api_router.include_router(products.router)
api_router.include_router(stock.router)
api_router.include_router(sales.router)
api_router.include_router(audit.router)

# Rotas CRUD padronizadas geradas automaticamente pela fábrica reutilizável
api_router.include_router(
    build_crud_router(
        prefix="/categories",
        tag="Categorias",
        model=Category,
        create_schema=CategoryCreate,
        update_schema=CategoryUpdate,
        read_schema=CategoryRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/price-tiers",
        tag="Faixas de Preço",
        model=PriceTier,
        create_schema=PriceTierCreate,
        update_schema=PriceTierUpdate,
        read_schema=PriceTierRead,
        search_fields=(),
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/category-prices",
        tag="Preços por Categoria",
        model=CategoryPrice,
        create_schema=CategoryPriceCreate,
        update_schema=CategoryPriceUpdate,
        read_schema=CategoryPriceRead,
        search_fields=(),
        order_by_field="created_at",
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/tags",
        tag="Tags",
        model=Tag,
        create_schema=TagCreate,
        update_schema=TagUpdate,
        read_schema=TagRead,
        order_by_field="name",
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/customers",
        tag="Clientes",
        model=Customer,
        create_schema=CustomerCreate,
        update_schema=CustomerUpdate,
        read_schema=CustomerRead,
        search_fields=("name", "phone", "document"),
        order_by_field="name",
        write_roles=(UserRole.ADMIN, UserRole.MANAGER, UserRole.OPERATOR),
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/payment-methods",
        tag="Formas de Pagamento",
        model=PaymentMethod,
        create_schema=PaymentMethodCreate,
        update_schema=PaymentMethodUpdate,
        read_schema=PaymentMethodRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/order-statuses",
        tag="Status de Pedido",
        model=OrderStatus,
        create_schema=OrderStatusCreate,
        update_schema=OrderStatusUpdate,
        read_schema=OrderStatusRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/stock-movement-reasons",
        tag="Motivos de Estoque",
        model=StockMovementReason,
        create_schema=StockMovementReasonCreate,
        update_schema=StockMovementReasonUpdate,
        read_schema=StockMovementReasonRead,
    )
)
api_router.include_router(
    build_crud_router(
        prefix="/settings",
        tag="Configurações",
        model=Setting,
        create_schema=SettingCreate,
        update_schema=SettingUpdate,
        read_schema=SettingRead,
        search_fields=("category", "key"),
        order_by_field="category",
        supports_soft_delete=False,
        write_roles=(UserRole.ADMIN,),
    )
)
