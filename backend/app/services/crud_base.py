"""Classe genérica reutilizável de CRUD para evitar repetição de código (DRY).

Centraliza listagem paginada, busca por ID, criação, atualização parcial,
soft delete (`active = false`), tratamento uniforme de erros SQL e AuditLog.
"""

from typing import Any, Generic, Sequence, TypeVar
from uuid import UUID

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.core.serializers import model_to_dict
from app.models.enums import AuditAction
from app.services.audit_service import audit_model_change

ModelT = TypeVar("ModelT")


def handle_db_error(exc: DBAPIError) -> HTTPException:
    """Converte erros de constraint/trigger do PostgreSQL em respostas HTTP claras."""
    msg = str(getattr(exc, "orig", exc))
    if isinstance(exc, IntegrityError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Conflito de integridade no banco de dados: {msg}",
        )
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Operação rejeitada pelas regras do banco de dados: {msg}",
    )


class CRUDBase(Generic[ModelT]):
    """Operações CRUD padrão reutilizáveis por qualquer entidade do sistema."""

    def __init__(
        self,
        model: type[ModelT],
        *,
        search_fields: Sequence[str] = (),
        order_by_field: str = "created_at",
        supports_soft_delete: bool = True,
    ) -> None:
        self.model = model
        self.search_fields = search_fields
        self.order_by_field = order_by_field
        self.supports_soft_delete = supports_soft_delete

    def get_or_404(self, db: Session, record_id: UUID) -> ModelT:
        """Busca um registro por UUID ou retorna 404 padronizado."""
        instance = db.get(self.model, record_id)
        if instance is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} não encontrado.",
            )
        return instance

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        active_only: bool = True,
        search: str | None = None,
    ) -> tuple[int, list[ModelT]]:
        """Retorna `(total, itens)` com paginação, filtro de ativos e busca textual."""
        stmt = select(self.model)

        if active_only and self.supports_soft_delete and hasattr(self.model, "active"):
            stmt = stmt.where(getattr(self.model, "active").is_(True))

        if search and self.search_fields:
            term = f"%{search.strip()}%"
            filters = [getattr(self.model, field).ilike(term) for field in self.search_fields]
            stmt = stmt.where(or_(*filters))

        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        if hasattr(self.model, self.order_by_field):
            stmt = stmt.order_by(getattr(self.model, self.order_by_field))

        items = list(db.scalars(stmt.offset(skip).limit(limit)).all())
        return total, items

    def create(
        self,
        db: Session,
        payload: BaseModel | dict[str, Any],
        *,
        user_id: UUID | None,
    ) -> ModelT:
        """Cria um registro, grava `AuditLog` e trata erros de banco."""
        data = payload.model_dump() if isinstance(payload, BaseModel) else dict(payload)
        instance = self.model(**data)
        try:
            db.add(instance)
            db.flush()  # Garante preenchimento de id e defaults antes do AuditLog
            audit_model_change(
                db,
                user_id=user_id,
                instance=instance,
                action=AuditAction.INSERT,
            )
            db.commit()
            db.refresh(instance)
            return instance
        except DBAPIError as exc:
            db.rollback()
            raise handle_db_error(exc) from exc

    def update(
        self,
        db: Session,
        record_id: UUID,
        payload: BaseModel | dict[str, Any],
        *,
        user_id: UUID | None,
    ) -> ModelT:
        """Atualiza parcialmente um registro e registra `old_data`/`new_data` no `AuditLog`."""
        instance = self.get_or_404(db, record_id)
        old_data = model_to_dict(instance)
        updates = (
            payload.model_dump(exclude_unset=True)
            if isinstance(payload, BaseModel)
            else dict(payload)
        )
        for field, value in updates.items():
            setattr(instance, field, value)

        try:
            db.flush()
            audit_model_change(
                db,
                user_id=user_id,
                instance=instance,
                action=AuditAction.UPDATE,
                old_data=old_data,
            )
            db.commit()
            db.refresh(instance)
            return instance
        except DBAPIError as exc:
            db.rollback()
            raise handle_db_error(exc) from exc

    def soft_delete(
        self,
        db: Session,
        record_id: UUID,
        *,
        user_id: UUID | None,
    ) -> ModelT:
        """Inativa o registro (`active = false`) sem perder histórico referenciado."""
        if not self.supports_soft_delete or not hasattr(self.model, "active"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{self.model.__name__} não suporta exclusão lógica.",
            )
        return self.update(db, record_id, {"active": False}, user_id=user_id)
