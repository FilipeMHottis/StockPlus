"""Schemas Pydantic compartilhados para respostas paginadas e modelos ORM."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORMBaseModel(BaseModel):
    """Base reutilizável com `from_attributes=True` para serializar modelos SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel, Generic[T]):
    """Envelope padrão de listagem paginada em toda a API."""

    total: int
    skip: int
    limit: int
    items: list[T]


class MessageResponse(BaseModel):
    """Resposta simples para ações ou healthchecks."""

    message: str
