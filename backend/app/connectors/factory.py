
from __future__ import annotations

from app.connectors.base import BaseConnector, ConnectionConfig
from app.connectors.mysql import MySQLConnector
from app.connectors.oracle import OracleConnector
from app.connectors.postgresql import PostgreSQLConnector
from app.connectors.sqlserver import SQLServerConnector
from app.core.exceptions import UnsupportedDatabaseError
from app.models.enums import DatabaseType

_CONNECTORS: dict[str, type[BaseConnector]] = {
    DatabaseType.POSTGRESQL.value: PostgreSQLConnector,
    DatabaseType.MYSQL.value: MySQLConnector,
    DatabaseType.ORACLE.value: OracleConnector,
    DatabaseType.SQLSERVER.value: SQLServerConnector,
}

def create_connector(database_type: str, config: ConnectionConfig) -> BaseConnector:
    cls = _CONNECTORS.get(database_type.upper())
    if cls is None:
        raise UnsupportedDatabaseError(f"Unsupported database type: {database_type}")
    return cls(config)
