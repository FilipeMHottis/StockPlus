"""Fábrica reutilizável de routers FastAPI para entidades CRUD padrão.

Reduz drasticamente código repetido mantendo paginação, busca, soft delete,
auditoria em `AuditLog`, controle de acesso (RBAC) e documentação Swagger completa.
"""

from typing import Sequence
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.enums import UserRole
from app.models.stock_and_admin import User
from app.schemas.common import PaginatedResponse
from app.services.crud_base import CRUDBase


def build_crud_router(
    *,
    prefix: str,
    tag: str,
    model: type,
    create_schema: type[BaseModel],
    update_schema: type[BaseModel],
    read_schema: type[BaseModel],
    search_fields: Sequence[str] = ("name",),
    order_by_field: str = "display_order",
    supports_soft_delete: bool = True,
    write_roles: tuple[UserRole, ...] = (UserRole.ADMIN, UserRole.MANAGER),
) -> APIRouter:
    """Gera automaticamente endpoints `GET`, `GET/{id}`, `POST`, `PATCH` e `DELETE`."""
    router = APIRouter(prefix=prefix, tags=[tag])
    crud = CRUDBase(
        model,
        search_fields=search_fields,
        order_by_field=order_by_field,
        supports_soft_delete=supports_soft_delete,
    )
    list_response_model = PaginatedResponse[read_schema]  # type: ignore[valid-type]
    write_dep = require_roles(*write_roles)

    @router.get("", response_model=list_response_model, summary=f"Listar {tag}")
    def list_items(
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=200),
        active_only: bool = Query(default=True),
        q: str | None = Query(default=None, description="Busca textual opcional"),
        db: Session = Depends(get_db),
        _: User = Depends(get_current_user),
    ):
        total, items = crud.list(
            db,
            skip=skip,
            limit=limit,
            active_only=active_only,
            search=q,
        )
        return {"total": total, "skip": skip, "limit": limit, "items": items}

    @router.get("/{record_id}", response_model=read_schema, summary=f"Detalhar {tag}")
    def get_item(
        record_id: UUID,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_user),
    ):
        return crud.get_or_404(db, record_id)

    @router.post(
        "",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
        summary=f"Criar {tag}",
    )
    def create_item(
        payload: create_schema,  # type: ignore[valid-type]
        db: Session = Depends(get_db),
        current_user: User = Depends(write_dep),
    ):
        return crud.create(db, payload, user_id=current_user.id)

    @router.patch("/{record_id}", response_model=read_schema, summary=f"Atualizar {tag}")
    def update_item(
        record_id: UUID,
        payload: update_schema,  # type: ignore[valid-type]
        db: Session = Depends(get_db),
        current_user: User = Depends(write_dep),
    ):
        return crud.update(db, record_id, payload, user_id=current_user.id)

    if supports_soft_delete:

        @router.delete("/{record_id}", response_model=read_schema, summary=f"Inativar {tag}")
        def delete_item(
            record_id: UUID,
            db: Session = Depends(get_db),
            current_user: User = Depends(write_dep),
        ):
            return crud.soft_delete(db, record_id, user_id=current_user.id)

    return router
