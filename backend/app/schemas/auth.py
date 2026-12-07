"""Schemas de autenticação JWT e gestão de usuários."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import UserRole
from app.schemas.common import ORMBaseModel


class TokenResponse(BaseModel):
    """Token Bearer retornado no endpoint OAuth2 `/auth/login`."""

    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    """Payload de criação de usuário (senha recebida em texto e hasheada em Argon2id)."""

    name: str = Field(..., min_length=2, max_length=150)
    username: str = Field(..., min_length=3, max_length=80)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = UserRole.OPERATOR


class UserUpdate(BaseModel):
    """Payload de atualização parcial de usuário."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    password: str | None = Field(default=None, min_length=6, max_length=128)
    role: UserRole | None = None
    active: bool | None = None


class UserRead(ORMBaseModel):
    """Representação pública de usuário (nunca expõe `password_hash`)."""

    id: UUID
    name: str
    username: str
    role: UserRole
    active: bool
    created_at: datetime
    updated_at: datetime
