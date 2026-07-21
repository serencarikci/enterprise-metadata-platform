
from __future__ import annotations

from typing import Any

from app.connectors.base import (
    BaseConnector,
    DiscoveredColumn,
    DiscoveredConstraint,
    DiscoveredIndex,
    DiscoveredSchema,
    DiscoveredTable,
)
from app.connectors.normalize import normalize_data_type
from app.core.exceptions import AuthenticationFailureError, ConnectionError_
from app.models.enums import DatabaseType


class SQLServerConnector(BaseConnector):

    database_type = DatabaseType.SQLSERVER.value

    def connect(self) -> None:
        try:
            import pyodbc
        except ImportError as exc:
            raise ConnectionError_("pyodbc package is required for SQL Server") from exc
        driver = self.config.options.get("driver", "ODBC Driver 18 for SQL Server")
        encrypt = "yes" if self.config.ssl_enabled else "no"
        conn_str = (
            f"DRIVER={{{driver}}};SERVER={self.config.host},{self.config.port};"
            f"DATABASE={self.config.database};UID={self.config.username};"
            f"PWD={self.config.password};Encrypt={encrypt};TrustServerCertificate=yes;"
        )
        try:
            self._conn = pyodbc.connect(conn_str, timeout=10)
        except Exception as exc:
            msg = str(exc).lower()
            if "login failed" in msg or "password" in msg:
                raise AuthenticationFailureError("SQL Server authentication failed") from exc
            raise ConnectionError_(f"Unable to connect to SQL Server: {exc}") from exc

    def quote_identifier(self, name: str) -> str:
        return "[" + name.replace("]", "]]") + "]"

    def test_connection(self) -> dict[str, Any]:
        self.connect()
        try:
            cur = self._conn.cursor()
            cur.execute("SELECT @@VERSION AS version, DB_NAME() AS dbname")
            row = cur.fetchone()
            return {
                "success": True,
                "database_type": self.database_type,
                "database": row[1],
                "server_version": str(row[0])[:200],
            }
        finally:
            self.close()

    def discover_schemas(self) -> list[DiscoveredSchema]:
        cur = self._conn.cursor()
        cur.execute(
            """
            SELECT name FROM sys.schemas
            WHERE name NOT IN ('sys', 'INFORMATION_SCHEMA', 'guest', 'db_owner',
                               'db_accessadmin', 'db_securityadmin', 'db_ddladmin',
                               'db_backupoperator', 'db_datareader', 'db_datawriter',
                               'db_denydatareader', 'db_denydatawriter')
            ORDER BY name
            """
        )
        return [
            DiscoveredSchema(name=r[0], catalog_name=self.config.database) for r in cur.fetchall()
        ]

    def discover_tables(self, schema_name: str) -> list[DiscoveredTable]:
        cur = self._conn.cursor()
        cur.execute(
            """
            SELECT t.name,
                   CASE WHEN t.type = 'V' THEN 'VIEW' ELSE 'TABLE' END,
                   CAST(ep.value AS nvarchar(max))
            FROM sys.objects t
            JOIN sys.schemas s ON s.schema_id = t.schema_id
            LEFT JOIN sys.extended_properties ep
              ON ep.major_id = t.object_id AND ep.minor_id = 0 AND ep.name = 'MS_Description'
            WHERE s.name = ? AND t.type IN ('U', 'V')
            ORDER BY t.name
            """,
            schema_name,
        )
        tables: list[DiscoveredTable] = []
        for name, asset_type, description in cur.fetchall():
            tables.append(
                DiscoveredTable(
                    schema_name=schema_name,
                    name=name,
                    asset_type=asset_type,
                    description=description,
                    columns=self.discover_columns(schema_name, name),
                )
            )
        return tables

    def discover_columns(self, schema_name: str, table_name: str) -> list[DiscoveredColumn]:
        cur = self._conn.cursor()
        cur.execute(
            """
            SELECT c.name, c.column_id, ty.name, c.max_length, c.precision, c.scale,
                   c.is_nullable, dc.definition,
                   CASE WHEN pk.column_id IS NOT NULL THEN 1 ELSE 0 END
            FROM sys.columns c
            JOIN sys.objects o ON o.object_id = c.object_id
            JOIN sys.schemas s ON s.schema_id = o.schema_id
            JOIN sys.types ty ON ty.user_type_id = c.user_type_id
            LEFT JOIN sys.default_constraints dc ON dc.object_id = c.default_object_id
            LEFT JOIN (
                SELECT ic.object_id, ic.column_id
                FROM sys.index_columns ic
                JOIN sys.indexes i ON i.object_id = ic.object_id AND i.index_id = ic.index_id
                WHERE i.is_primary_key = 1
            ) pk ON pk.object_id = c.object_id AND pk.column_id = c.column_id
            WHERE s.name = ? AND o.name = ?
            ORDER BY c.column_id
            """,
            schema_name,
            table_name,
        )
        result: list[DiscoveredColumn] = []
        for r in cur.fetchall():
            native = r[2]
            result.append(
                DiscoveredColumn(
                    name=r[0],
                    ordinal_position=int(r[1]),
                    native_data_type=native,
                    normalized_data_type=normalize_data_type(native),
                    length=int(r[3]) if r[3] is not None else None,
                    precision=int(r[4]) if r[4] is not None else None,
                    scale=int(r[5]) if r[5] is not None else None,
                    nullable=bool(r[6]),
                    default_value=r[7],
                    is_primary_key=bool(r[8]),
                )
            )
        return result

    def discover_constraints(self, schema_name: str) -> list[DiscoveredConstraint]:
        cur = self._conn.cursor()
        cur.execute(
            """
            SELECT kc.name, s.name, o.name, kc.type_desc
            FROM sys.key_constraints kc
            JOIN sys.objects o ON o.object_id = kc.parent_object_id
            JOIN sys.schemas s ON s.schema_id = o.schema_id
            WHERE s.name = ?
            """,
            schema_name,
        )
        results: list[DiscoveredConstraint] = []
        for name, sch, table, type_desc in cur.fetchall():
            ctype = "PRIMARY_KEY" if "PRIMARY" in type_desc else "UNIQUE"
            results.append(
                DiscoveredConstraint(
                    schema_name=sch,
                    table_name=table,
                    name=name,
                    constraint_type=ctype,
                    definition=type_desc,
                )
            )
        cur.execute(
            """
            SELECT fk.name, s.name, o.name, rs.name, ro.name
            FROM sys.foreign_keys fk
            JOIN sys.objects o ON o.object_id = fk.parent_object_id
            JOIN sys.schemas s ON s.schema_id = o.schema_id
            JOIN sys.objects ro ON ro.object_id = fk.referenced_object_id
            JOIN sys.schemas rs ON rs.schema_id = ro.schema_id
            WHERE s.name = ?
            """,
            schema_name,
        )
        for name, sch, table, rsch, rtable in cur.fetchall():
            results.append(
                DiscoveredConstraint(
                    schema_name=sch,
                    table_name=table,
                    name=name,
                    constraint_type="FOREIGN_KEY",
                    definition=f"FK -> {rsch}.{rtable}",
                    referenced_schema=rsch,
                    referenced_table=rtable,
                )
            )
        return results

    def discover_indexes(self, schema_name: str) -> list[DiscoveredIndex]:
        cur = self._conn.cursor()
        cur.execute(
            """
            SELECT i.name, s.name, o.name, i.is_unique, i.type_desc
            FROM sys.indexes i
            JOIN sys.objects o ON o.object_id = i.object_id
            JOIN sys.schemas s ON s.schema_id = o.schema_id
            WHERE s.name = ? AND i.name IS NOT NULL AND i.is_primary_key = 0
            """,
            schema_name,
        )
        return [
            DiscoveredIndex(
                schema_name=r[1],
                table_name=r[2],
                name=r[0],
                is_unique=bool(r[3]),
                index_type=r[4],
            )
            for r in cur.fetchall()
        ]

    def get_sample_rows(
        self,
        schema_name: str,
        table_name: str,
        columns: list[str],
        limit: int,
    ) -> list[dict[str, Any]]:
        if not columns:
            return []
        quoted = ", ".join(self.quote_identifier(c) for c in columns)
        sql = (
            f"SELECT TOP ({int(limit)}) {quoted} FROM "
            f"{self.quote_identifier(schema_name)}.{self.quote_identifier(table_name)}"
        )
        cur = self._conn.cursor()
        cur.execute(sql)
        colnames = [d[0] for d in cur.description]
        return [dict(zip(colnames, row, strict=False)) for row in cur.fetchall()]
