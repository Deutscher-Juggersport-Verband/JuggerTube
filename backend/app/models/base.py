from datetime import UTC, datetime
from enum import Enum

from sqlalchemy import JSON, Boolean, DateTime, Enum as SAEnum, false, text
from sqlalchemy.orm import Mapped, mapped_column

# Längen für Spalten mit Index (utf8mb4: max. 3072 Byte pro Index)
NAME_LENGTH = 255
LINK_LENGTH = 500


def utcnow() -> datetime:
    """Aktueller Zeitpunkt in UTC (ohne Zeitzone gespeichert)."""
    return datetime.now(UTC).replace(tzinfo=None)


def enum_column(enum_cls: type[Enum]) -> SAEnum:
    """Enum-Spalte, die die (kleingeschriebenen) Werte speichert, nicht die Namen."""
    return SAEnum(
        enum_cls,
        name=enum_cls.__name__.lower(),
        values_callable=lambda members: [m.value for m in members],
        validate_strings=True,
    )


def aliases_column():
    """Aliase (datenmodell.md): JSON-Liste von strings, Standard leere Liste."""
    return mapped_column(JSON, nullable=False, default=list, server_default=text("(JSON_ARRAY())"))


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class SoftDeleteMixin:
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )


def active_value(column: str) -> str:
    """SQL-Ausdruck für eine generierte Spalte: Wert nur bei nicht gelöschten Einträgen.

    MySQL kennt keine partiellen Unique-Indizes. Gelöschte Einträge bekommen NULL;
    NULL-Werte verletzen einen Unique-Index nicht. So gilt die Eindeutigkeit nur
    unter nicht gelöschten Einträgen.
    """
    return f"IF(is_deleted, NULL, {column})"
