"""Persistent memory: SQLite in the data folder, WAL mode, one repository per record type."""

from questionme.store.migrations import LATEST_VERSION, MIGRATIONS, Migration
from questionme.store.sqlite import (
    AppendOnlyError,
    DatabaseDamagedError,
    DuplicateRecordError,
    RecordNotFoundError,
    Repository,
    SchemaTooNewError,
    Store,
    StoreError,
    VersionConflictError,
    connect,
    migrate,
)

__all__ = [
    "LATEST_VERSION",
    "MIGRATIONS",
    "AppendOnlyError",
    "DatabaseDamagedError",
    "DuplicateRecordError",
    "Migration",
    "RecordNotFoundError",
    "Repository",
    "SchemaTooNewError",
    "Store",
    "StoreError",
    "VersionConflictError",
    "connect",
    "migrate",
]
