"""Endpoints de autenticação JWT (OAuth2) e gestão de usuários (`ADMIN`)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.core.serializers import model_to_dict
from app.models.enums import AuditAction, UserRole
from app.models.stock_and_admin import User
from app.schemas.auth import TokenResponse, UserCreate, UserRead, UserUpdate
from app.schemas.common import PaginatedResponse
from app.services.audit_service import audit_model_change
from app.services.crud_base import CRUDBase, handle_db_error

router = APIRouter(tags=["Autenticação & Usuários"])
users_crud = CRUDBase(User, search_fields=("name", "username"), order_by_field="name")


@router.post("/auth/login", response_model=TokenResponse, summary="Autenticar usuário e obter JWT")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Valida credenciais OAuth2 (`username` + `password`) e retorna Bearer Token JWT."""
    user = db.scalar(select(User).where(User.username == form_data.username))
    if user is None or not user.active or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token)


@router.get("/auth/me", response_model=UserRead, summary="Dados do usuário autenticado")
def read_me(current_user: User = Depends(get_current_user)) -> User:
    """Retorna o perfil do usuário dono do token Bearer atual."""
    return current_user


@router.get("/users", response_model=PaginatedResponse[UserRead], summary="Listar usuários (ADMIN)")
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    active_only: bool = Query(default=True),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    total, items = users_crud.list(db, skip=skip, limit=limit, active_only=active_only, search=q)
    return {"total": total, "skip": skip, "limit": limit, "items": items}


@router.post(
    "/users",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar usuário (ADMIN)",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    data = payload.model_dump(exclude={"password"})
    data["password_hash"] = hash_password(payload.password)
    return users_crud.create(db, data, user_id=current_user.id)


@router.patch("/users/{user_id}", response_model=UserRead, summary="Atualizar usuário (ADMIN)")
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    user = users_crud.get_or_404(db, user_id)
    old_data = model_to_dict(user)
    updates = payload.model_dump(exclude_unset=True)
    if "password" in updates:
        password = updates.pop("password")
        if password is not None:
            user.password_hash = hash_password(password)
    for field, value in updates.items():
        setattr(user, field, value)

    try:
        db.flush()
        audit_model_change(
            db,
            user_id=current_user.id,
            instance=user,
            action=AuditAction.UPDATE,
            old_data=old_data,
        )
        db.commit()
        db.refresh(user)
        return user
    except DBAPIError as exc:
        db.rollback()
        raise handle_db_error(exc) from exc


@router.delete("/users/{user_id}", response_model=UserRead, summary="Inativar usuário (ADMIN)")
def deactivate_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    return users_crud.soft_delete(db, user_id, user_id=current_user.id)
