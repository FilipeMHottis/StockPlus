"""Configurações centrais da API Stock Plus carregadas via variáveis de ambiente."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Configurações validadas automaticamente pelo Pydantic Settings.

    Lê variáveis de ambiente do sistema ou do arquivo `backend/.env`.
    """

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Stock Plus API"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = (
        "postgresql+pg8000://stockplus:stockplus_dev_password@127.0.0.1:5432/stockplus"
    )

    SECRET_KEY: str = "dev-only-insecure-change-me-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "*"
    ALLOW_NEGATIVE_STOCK_DEFAULT: bool = False

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Garante que URLs `postgresql://` usem o driver puro `pg8000` por padrão."""
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+pg8000://", 1)
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Converte `CORS_ORIGINS` separado por vírgula em lista para o middleware."""
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Retorna instância única (cacheada) das configurações."""
    return Settings()


settings = get_settings()
