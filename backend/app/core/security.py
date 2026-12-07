"""Utilitários de segurança: hash de senhas (Argon2id), JWT e controle de acesso (RBAC)."""

from datetime import datetime, timedelta, timezone
from typing import Callable
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.enums import UserRole
from app.models.stock_and_admin import User

# PasswordHash.recommended() utiliza Argon2id (padrão recomendado pela doc do FastAPI)
password_hasher = PasswordHash.recommended()

# Integra com o botão "Authorize" automático do Swagger UI (/docs)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def hash_password(plain_password: str) -> str:
    """Gera hash seguro Argon2id para armazenamento em `users.password_hash`."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compara senha em texto plano com o hash salvo no banco."""
    try:
        return password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(user_id: UUID, role: UserRole) -> str:
    """Emite um JWT assinado contendo ID do usuário (`sub`) e papel (`role`)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Valida o Bearer Token JWT e retorna o usuário ativo autenticado."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token de autenticação inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = UUID(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    user = db.get(User, user_id)
    if user is None or not user.active:
        raise credentials_exception
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    """Fábrica de dependency reutilizável para restringir rotas por papel (RBAC).

    Exemplo:
        `current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER))`
    """

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if allowed_roles and current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não possui permissão para executar esta operação.",
            )
        return current_user

    return _role_checker
