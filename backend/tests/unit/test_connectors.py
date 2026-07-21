

from __future__ import annotations

import pytest

from app.connectors.base import ConnectionConfig
from app.connectors.factory import create_connector
from app.connectors.mysql import MySQLConnector
from app.connectors.oracle import OracleConnector
from app.connectors.postgresql import PostgreSQLConnector
from app.connectors.sqlserver import SQLServerConnector
from app.core.exceptions import UnsupportedDatabaseError
from app.models.enums import DatabaseType


def _cfg() -> ConnectionConfig:
    return ConnectionConfig(
        host="localhost",
        port=5432,
        database="db",
        username="u",
        password="p",
    )

def test_factory_returns_expected_classes() -> None:
    assert isinstance(create_connector(DatabaseType.POSTGRESQL.value, _cfg()), PostgreSQLConnector)
    assert isinstance(create_connector(DatabaseType.MYSQL.value, _cfg()), MySQLConnector)
    assert isinstance(create_connector(DatabaseType.ORACLE.value, _cfg()), OracleConnector)
    assert isinstance(create_connector(DatabaseType.SQLSERVER.value, _cfg()), SQLServerConnector)

def test_factory_rejects_unknown() -> None:
    with pytest.raises(UnsupportedDatabaseError):
        create_connector("SQLITE", _cfg())

def test_quote_identifiers() -> None:
    pg = PostgreSQLConnector(_cfg())
    assert pg.quote_identifier('weird"name') == '"weird""name"'
    my = MySQLConnector(_cfg())
    assert my.quote_identifier("t`x") == "`t``x`"
    ora = OracleConnector(_cfg())
    assert ora.quote_identifier("T") == '"T"'
    mssql = SQLServerConnector(_cfg())
    assert mssql.quote_identifier("T]") == "[T]]]"

def test_connectors_implement_required_methods() -> None:
    required = [
        "test_connection",
        "discover_schemas",
        "discover_tables",
        "discover_columns",
        "discover_constraints",
        "discover_indexes",
        "get_sample_rows",
        "quote_identifier",
        "connect",
        "close",
    ]
    for cls in (PostgreSQLConnector, MySQLConnector, OracleConnector, SQLServerConnector):
        for method in required:
            assert callable(getattr(cls, method))
