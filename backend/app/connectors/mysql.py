
from __future__ import annotations

from typing import Any

import pymysql
from pymysql.cursors import DictCursor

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


class MySQLConnector(BaseConnector):
    database_type = DatabaseType.MYSQL.value

    def connect(self) -> None:
        try:
            self._conn = pymysql.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.username,
                password=self.config.password,
                database=self.config.database,
                connect_timeout=10,
                cursorclass=DictCursor,
                ssl={"ssl": {}} if self.config.ssl_enabled else None,
            )
        except pymysql.err.OperationalError as exc:
            code = exc.args[0] if exc.args else 0
            if code in (1045, 1698):
                raise AuthenticationFailureError("MySQL authentication failed") from exc
            raise ConnectionError_(f"Unable to connect to MySQL: {exc}") from exc

    def test_connection(self) -> dict[str, Any]:
        self.connect()
        try:
            with self._conn.cursor() as cur:
                cur.execute("SELECT VERSION() AS version, DATABASE() AS database_name")
                row = cur.fetchone()
            return {
                "success": True,
                "database_type": self.database_type,
                "database": row["database_name"],
                "server_version": row["version"],
            }
        finally:
            self.close()

    def quote_identifier(self, name: str) -> str:
        return "`" + name.replace("`", "``") + "`"

    def discover_schemas(self) -> list[DiscoveredSchema]:
        sql = """
            SELECT SCHEMA_NAME AS name
            FROM information_schema.SCHEMATA
            WHERE SCHEMA_NAME NOT IN ('information_schema', 'mysql', 'performance_schema', 'sys')
            ORDER BY SCHEMA_NAME
        """
        with self._conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
        return [DiscoveredSchema(name=r["name"], catalog_name=self.config.database) for r in rows]

    def discover_tables(self, schema_name: str) -> list[DiscoveredTable]:
        sql = """
            SELECT TABLE_NAME AS name,
                   CASE WHEN TABLE_TYPE = 'VIEW' THEN 'VIEW' ELSE 'TABLE' END AS asset_type,
                   TABLE_COMMENT AS description,
                   TABLE_ROWS AS estimated_row_count
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s
            ORDER BY TABLE_NAME
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            rows = cur.fetchall()
        tables: list[DiscoveredTable] = []
        for r in rows:
            view_def = None
            if r["asset_type"] == "VIEW":
                view_def = self._get_view_definition(schema_name, r["name"])
            tables.append(
                DiscoveredTable(
                    schema_name=schema_name,
                    name=r["name"],
                    asset_type=r["asset_type"],
                    description=r["description"] or None,
                    estimated_row_count=int(r["estimated_row_count"] or 0),
                    view_definition=view_def,
                    columns=self.discover_columns(schema_name, r["name"]),
                )
            )
        return tables

    def _get_view_definition(self, schema_name: str, view_name: str) -> str | None:
        sql = """
            SELECT VIEW_DEFINITION FROM information_schema.VIEWS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name, view_name))
            row = cur.fetchone()
        return row["VIEW_DEFINITION"] if row else None

    def discover_columns(self, schema_name: str, table_name: str) -> list[DiscoveredColumn]:
        sql = """
            SELECT COLUMN_NAME AS name,
                   ORDINAL_POSITION AS ordinal_position,
                   COLUMN_TYPE AS native_data_type,
                   DATA_TYPE AS data_type,
                   IS_NULLABLE AS is_nullable,
                   COLUMN_DEFAULT AS default_value,
                   COLUMN_COMMENT AS description,
                   CHARACTER_MAXIMUM_LENGTH AS length,
                   NUMERIC_PRECISION AS `precision`,
                   NUMERIC_SCALE AS scale,
                   COLUMN_KEY AS column_key
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name, table_name))
            rows = cur.fetchall()
        result: list[DiscoveredColumn] = []
        for r in rows:
            key = r["column_key"] or ""
            result.append(
                DiscoveredColumn(
                    name=r["name"],
                    ordinal_position=r["ordinal_position"],
                    native_data_type=r["native_data_type"],
                    normalized_data_type=normalize_data_type(r["data_type"]),
                    length=r["length"],
                    precision=r["precision"],
                    scale=r["scale"],
                    nullable=r["is_nullable"] == "YES",
                    default_value=None if r["default_value"] is None else str(r["default_value"]),
                    description=r["description"] or None,
                    is_primary_key=key == "PRI",
                    is_foreign_key=False,
                    is_unique=key in {"UNI", "PRI"},
                )
            )

        fk_cols = {
            c
            for cons in self.discover_constraints(schema_name)
            if cons.table_name == table_name and cons.constraint_type == "FOREIGN_KEY"
            for c in cons.columns
        }
        for col in result:
            if col.name in fk_cols:
                col.is_foreign_key = True
        return result

    def discover_constraints(self, schema_name: str) -> list[DiscoveredConstraint]:
        results: list[DiscoveredConstraint] = []

        sql_keys = """
            SELECT tc.CONSTRAINT_NAME AS name,
                   tc.TABLE_NAME AS table_name,
                   tc.CONSTRAINT_TYPE AS constraint_type,
                   GROUP_CONCAT(kcu.COLUMN_NAME ORDER BY kcu.ORDINAL_POSITION) AS columns
            FROM information_schema.TABLE_CONSTRAINTS tc
            JOIN information_schema.KEY_COLUMN_USAGE kcu
              ON tc.CONSTRAINT_SCHEMA = kcu.CONSTRAINT_SCHEMA
             AND tc.CONSTRAINT_NAME = kcu.CONSTRAINT_NAME
             AND tc.TABLE_NAME = kcu.TABLE_NAME
            WHERE tc.TABLE_SCHEMA = %s
              AND tc.CONSTRAINT_TYPE IN ('PRIMARY KEY', 'UNIQUE')
            GROUP BY tc.CONSTRAINT_NAME, tc.TABLE_NAME, tc.CONSTRAINT_TYPE
        """
        with self._conn.cursor() as cur:
            cur.execute(sql_keys, (schema_name,))
            for r in cur.fetchall():
                ctype = "PRIMARY_KEY" if r["constraint_type"] == "PRIMARY KEY" else "UNIQUE"
                results.append(
                    DiscoveredConstraint(
                        schema_name=schema_name,
                        table_name=r["table_name"],
                        name=r["name"],
                        constraint_type=ctype,
                        definition=f"{r['constraint_type']} ({r['columns']})",
                        columns=(r["columns"] or "").split(","),
                    )
                )

        sql_fk = """
            SELECT kcu.CONSTRAINT_NAME AS name,
                   kcu.TABLE_NAME AS table_name,
                   GROUP_CONCAT(kcu.COLUMN_NAME ORDER BY kcu.ORDINAL_POSITION) AS columns,
                   kcu.REFERENCED_TABLE_SCHEMA AS referenced_schema,
                   kcu.REFERENCED_TABLE_NAME AS referenced_table,
                   GROUP_CONCAT(kcu.REFERENCED_COLUMN_NAME ORDER BY kcu.ORDINAL_POSITION)
                     AS referenced_columns
            FROM information_schema.KEY_COLUMN_USAGE kcu
            WHERE kcu.TABLE_SCHEMA = %s
              AND kcu.REFERENCED_TABLE_NAME IS NOT NULL
            GROUP BY kcu.CONSTRAINT_NAME, kcu.TABLE_NAME,
                     kcu.REFERENCED_TABLE_SCHEMA, kcu.REFERENCED_TABLE_NAME
        """
        with self._conn.cursor() as cur:
            cur.execute(sql_fk, (schema_name,))
            for r in cur.fetchall():
                results.append(
                    DiscoveredConstraint(
                        schema_name=schema_name,
                        table_name=r["table_name"],
                        name=r["name"],
                        constraint_type="FOREIGN_KEY",
                        definition=(
                            f"FOREIGN KEY ({r['columns']}) REFERENCES "
                            f"{r['referenced_table']}({r['referenced_columns']})"
                        ),
                        columns=(r["columns"] or "").split(","),
                        referenced_schema=r["referenced_schema"],
                        referenced_table=r["referenced_table"],
                        referenced_columns=(r["referenced_columns"] or "").split(","),
                    )
                )

        sql_check = """
            SELECT CONSTRAINT_NAME AS name, TABLE_NAME AS table_name, CHECK_CLAUSE AS definition
            FROM information_schema.CHECK_CONSTRAINTS
            WHERE CONSTRAINT_SCHEMA = %s
        """
        try:
            with self._conn.cursor() as cur:
                cur.execute(sql_check, (schema_name,))
                for r in cur.fetchall():
                    results.append(
                        DiscoveredConstraint(
                            schema_name=schema_name,
                            table_name=r["table_name"],
                            name=r["name"],
                            constraint_type="CHECK",
                            definition=r["definition"],
                        )
                    )
        except Exception:
            pass
        return results

    def discover_indexes(self, schema_name: str) -> list[DiscoveredIndex]:
        sql = """
            SELECT TABLE_NAME AS table_name,
                   INDEX_NAME AS name,
                   NON_UNIQUE AS non_unique,
                   INDEX_TYPE AS index_type,
                   GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS columns
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = %s AND INDEX_NAME != 'PRIMARY'
            GROUP BY TABLE_NAME, INDEX_NAME, NON_UNIQUE, INDEX_TYPE
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            rows = cur.fetchall()
        return [
            DiscoveredIndex(
                schema_name=schema_name,
                table_name=r["table_name"],
                name=r["name"],
                is_unique=not bool(r["non_unique"]),
                index_type=r["index_type"],
                definition=f"{r['index_type']} ({r['columns']})",
                columns=[(c, "ASC") for c in (r["columns"] or "").split(",") if c],
            )
            for r in rows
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
            f"SELECT {quoted} FROM "
            f"{self.quote_identifier(schema_name)}.{self.quote_identifier(table_name)} "
            f"LIMIT %s"
        )
        with self._conn.cursor() as cur:
            cur.execute(sql, (limit,))
            return list(cur.fetchall())
