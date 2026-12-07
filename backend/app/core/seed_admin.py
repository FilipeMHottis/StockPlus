"""Utilitário CLI para criar o administrador inicial ou preparar usuários de teste."""

import argparse

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.enums import AuditAction, UserRole
from app.models.stock_and_admin import User
from app.services.audit_service import audit_model_change


def create_initial_admin(name: str, username: str, password: str) -> None:
    """Cria um usuário ADMIN se o username ainda não existir no banco."""
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.username == username))
        if existing is not None:
            print(f"Usuário '{username}' já existe (id={existing.id}).")
            return

        admin = User(
            name=name,
            username=username,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
            active=True,
        )
        db.add(admin)
        db.flush()
        audit_model_change(db, user_id=None, instance=admin, action=AuditAction.INSERT)
        db.commit()
        print(f"Administrador '{username}' criado com sucesso (id={admin.id}).")


def sync_test_users_password(password: str = "teste123") -> None:
    """Atualiza os hashes dos usuários fictícios de `test_data.sql` para login real em dev/teste."""
    test_usernames = ("admin.teste", "gerente.teste", "caixa.teste")
    hashed = hash_password(password)
    with SessionLocal() as db:
        updated = 0
        for username in test_usernames:
            user = db.scalar(select(User).where(User.username == username))
            if user is not None:
                user.password_hash = hashed
                updated += 1
        db.commit()
        print(f"Senhas de teste configuradas para {updated} usuário(s) (senha='{password}').")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gerencia usuário admin inicial ou senhas de teste.")
    parser.add_argument("--seed-test-users", action="store_true", help="Ativa senha padrão 'teste123' nos usuários fictícios.")
    parser.add_argument("--name", default="Administrador")
    parser.add_argument("--username")
    parser.add_argument("--password")
    args = parser.parse_args()

    if args.seed_test_users:
        sync_test_users_password(args.password or "teste123")
    else:
        if not args.username or not args.password:
            parser.error("Informe --username e --password (ou use --seed-test-users).")
        create_initial_admin(args.name, args.username, args.password)
