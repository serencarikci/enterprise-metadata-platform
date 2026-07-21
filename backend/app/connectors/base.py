
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DiscoveredColumn:
    name: str
    ordinal_position: int
    native_data_type: str
    normalized_data_type: str
    length: int | None = None
    precision: int | None = None
    scale: int | None = None
    nullable: bool = True
    default_value: str | None = None
    description: str | None = None
    is_primary_key: bool = False
    is_foreign_key: bool = False
    is_unique: bool = False

@dataclass
class DiscoveredTable:
    schema_name: str
    name: str
    asset_type: str
    description: str | None = None
    estimated_row_count: int | None = None
    view_definition: str | None = None
    columns: list[DiscoveredColumn] = field(default_factory=list)

@dataclass
class DiscoveredConstraint:
    schema_name: str
    table_name: str
    name: str
    constraint_type: str
    definition: str | None = None
    columns: list[str] = field(default_factory=list)
    referenced_schema: str | None = None
    referenced_table: str | None = None
    referenced_columns: list[str] = field(default_factory=list)

@dataclass
class DiscoveredIndex:
    schema_name: str
    table_name: str
    name: str
    is_unique: bool
    index_type: str | None = None
    definition: str | None = None
    columns: list[tuple[str, str]] = field(default_factory=list)

@dataclass
class DiscoveredSchema:
    name: str
    catalog_name: str | None = None
    description: str | None = None
    owner_name: str | None = None

@dataclass
class ConnectionConfig:
    host: str
    port: int
    database: str
    username: str
    password: str
    ssl_enabled: bool = False
    options: dict[str, Any] = field(default_factory=dict)

class BaseConnector(ABC):

    database_type: str

    def __init__(self, config: ConnectionConfig) -> None:
        self.config = config
        self._conn: Any = None

    @abstractmethod
    def connect(self) -> None: ...

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    @abstractmethod
    def test_connection(self) -> dict[str, Any]: ...

    @abstractmethod
    def discover_schemas(self) -> list[DiscoveredSchema]: ...

    @abstractmethod
    def discover_tables(self, schema_name: str) -> list[DiscoveredTable]: ...

    @abstractmethod
    def discover_columns(self, schema_name: str, table_name: str) -> list[DiscoveredColumn]: ...

    @abstractmethod
    def discover_constraints(self, schema_name: str) -> list[DiscoveredConstraint]: ...

    @abstractmethod
    def discover_indexes(self, schema_name: str) -> list[DiscoveredIndex]: ...

    @abstractmethod
    def get_sample_rows(
        self,
        schema_name: str,
        table_name: str,
        columns: list[str],
        limit: int,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def quote_identifier(self, name: str) -> str: ...

    def __enter__(self) -> BaseConnector:
        self.connect()
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
