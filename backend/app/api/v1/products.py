"""Endpoints de Produtos com suporte a Tags N:N e busca por código de barras."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.core.serializers import model_to_dict
from app.models.catalog import Product, Tag
from app.models.enums import AuditAction, UserRole
from app.models.stock_and_admin import User
from app.schemas.catalog import ProductCreate, ProductRead, ProductUpdate
from app.schemas.common import PaginatedResponse
from app.services.audit_service import audit_model_change
from app.services.crud_base import handle_db_error

router = APIRouter(prefix="/products", tags=["Produtos"])


def _load_tags(db: Session, tag_ids: list[UUID]) -> list[Tag]:
    if not tag_ids:
        return []
    tags = list(db.scalars(select(Tag).where(Tag.id.in_(tag_ids), Tag.active.is_(True))).all())
    if len(tags) != len(set(tag_ids)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Uma ou mais tags informadas não existem ou estão inativas.",
        )
    return tags


def _get_product_or_404(db: Session, product_id: UUID) -> Product:
    product = db.scalar(
        select(Product).options(selectinload(Product.tags)).where(Product.id == product_id)
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produto não encontrado.")
    return product


@router.get("", response_model=PaginatedResponse[ProductRead], summary="Listar produtos")
def list_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    active_only: bool = Query(default=True),
    category_id: UUID | None = Query(default=None),
    barcode: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Product).options(selectinload(Product.tags))
    if active_only:
        stmt = stmt.where(Product.active.is_(True))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if barcode is not None:
        stmt = stmt.where(Product.barcode == barcode)
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(term), Product.barcode.ilike(term)))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(db.scalars(stmt.order_by(Product.display_order, Product.name).offset(skip).limit(limit)).all())
    return {"total": total, "skip": skip, "limit": limit, "items": items}


@router.get("/{product_id}", response_model=ProductRead, summary="Detalhar produto")
def get_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Product:
    return _get_product_or_404(db, product_id)


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar produto",
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> Product:
    data = payload.model_dump(exclude={"tag_ids"})
    product = Product(**data)
    product.tags = _load_tags(db, payload.tag_ids)

    try:
        db.add(product)
        db.flush()
        audit_model_change(db, user_id=current_user.id, instance=product, action=AuditAction.INSERT)
        db.commit()
    except DBAPIError as exc:
        db.rollback()
        raise handle_db_error(exc) from exc

    return _get_product_or_404(db, product.id)


@router.patch("/{product_id}", response_model=ProductRead, summary="Atualizar produto")
def update_product(
    product_id: UUID,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> Product:
    product = _get_product_or_404(db, product_id)
    old_data = model_to_dict(product)
    updates = payload.model_dump(exclude_unset=True)

    if "tag_ids" in updates:
        tag_ids = updates.pop("tag_ids")
        if tag_ids is not None:
            product.tags = _load_tags(db, tag_ids)

    for field, value in updates.items():
        setattr(product, field, value)

    try:
        db.flush()
        audit_model_change(
            db,
            user_id=current_user.id,
            instance=product,
            action=AuditAction.UPDATE,
            old_data=old_data,
        )
        db.commit()
    except DBAPIError as exc:
        db.rollback()
        raise handle_db_error(exc) from exc

    return _get_product_or_404(db, product.id)


@router.delete("/{product_id}", response_model=ProductRead, summary="Inativar produto")
def delete_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> Product:
    return update_product(product_id, ProductUpdate(active=False), db, current_user)
