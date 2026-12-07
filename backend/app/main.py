"""Ponto de entrada principal da aplicação FastAPI (Stock Plus API)."""

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import get_db

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "API oficial do **Stock Plus** — gestão de vendas em quantidade, "
        "precificação automática por faixa, múltiplos pagamentos e controle de estoque."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["Saúde"], summary="Verificar disponibilidade da API e do PostgreSQL")
def healthcheck(db: Session = Depends(get_db)) -> dict[str, str]:
    """Executa `SELECT 1` no PostgreSQL para confirmar que API e banco estão operacionais."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Banco de dados indisponível.",
        ) from exc
    return {"status": "ok", "database": "ok"}
