"""Enums de domínio espelhando os tipos ENUM do PostgreSQL."""

from enum import Enum

from sqlalchemy.dialects.postgresql import ENUM as PgEnum


class MovementType(str, Enum):
    """Direção de uma movimentação de estoque (`movement_type_enum`)."""

    ENTRY = "ENTRY"
    EXIT = "EXIT"


class UserRole(str, Enum):
    """Papéis de acesso no sistema (`user_role_enum`)."""

    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    OPERATOR = "OPERATOR"


class SettingValueType(str, Enum):
    """Tipos suportados para parsing em `settings.value` (`setting_value_type_enum`)."""

    STRING = "STRING"
    INTEGER = "INTEGER"
    DECIMAL = "DECIMAL"
    BOOLEAN = "BOOLEAN"
    JSON = "JSON"


class AuditAction(str, Enum):
    """Operações rastreadas em `audit_logs` (`audit_action_enum`)."""

    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


# Objetos de tipo PostgreSQL reutilizados nos modelos ORM (create_type=False pois já existem no schema)
movement_type_pg = PgEnum(MovementType, name="movement_type_enum", create_type=False)
user_role_pg = PgEnum(UserRole, name="user_role_enum", create_type=False)
setting_value_type_pg = PgEnum(SettingValueType, name="setting_value_type_enum", create_type=False)
audit_action_pg = PgEnum(AuditAction, name="audit_action_enum", create_type=False)
