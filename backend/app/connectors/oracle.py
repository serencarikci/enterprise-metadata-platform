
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


class OracleConnector(BaseConnector):

    database_type = DatabaseType.ORACLE.value

    def connect(self) -> None:
        try:
            import oracledb
        except ImportError as exc:
            raise ConnectionError_("oracledb package is required for Oracle") from exc
        dsn = self.config.options.get("dsn") or (
            f"{self.config.host}:{self.config.port}/{self.config.database}"
        )
        try:
            self._conn = oracledb.connect(
                user=self.config.username,
                password=self.config.password,
                dsn=dsn,
            )
        except Exception as exc:
            msg = str(exc).lower()
            if "ora-01017" in msg or "password" in msg or "login" in msg:
                raise AuthenticationFailureError("Oracle authentication failed") from exc
            raise ConnectionError_(f"Unable to connect to Oracle: {exc}") from exc

    def quote_identifier(self, name: str) -> str:
        return '"' + name.replace('"', '""') + '"'

    def test_connection(self) -> dict[str, Any]:
        self.connect()
        try:
            with self._conn.cursor() as cur:
                cur.execute("SELECT banner FROM v$version WHERE ROWNUM = 1")
                row = cur.fetchone()
            return {
                "success": True,
                "database_type": self.database_type,
                "database": self.config.database,
                "server_version": row[0] if row else "unknown",
            }
        finally:
            self.close()

    def discover_schemas(self) -> list[DiscoveredSchema]:
        sql = """
            SELECT username AS name FROM all_users
            WHERE oracle_maintained = 'N'
            ORDER BY username
        """
        with self._conn.cursor() as cur:
            cur.execute(sql)
            return [DiscoveredSchema(name=r[0], catalog_name=self.config.database) for r in cur]

    def discover_tables(self, schema_name: str) -> list[DiscoveredTable]:
        sql = """
            SELECT table_name, 'TABLE' AS asset_type, comments
            FROM all_tab_comments
            WHERE owner = :owner AND table_type = 'TABLE'
            UNION ALL
            SELECT view_name, 'VIEW', NULL FROM all_views WHERE owner = :owner
            ORDER BY 1
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, {"owner": schema_name.upper()})
            rows = cur.fetchall()
        tables: list[DiscoveredTable] = []
        for name, asset_type, comments in rows:
            tables.append(
                DiscoveredTable(
                    schema_name=schema_name,
                    name=name,
                    asset_type=asset_type,
                    description=comments,
                    columns=self.discover_columns(schema_name, name),
                )
            )
        return tables

    def discover_columns(self, schema_name: str, table_name: str) -> list[DiscoveredColumn]:
        sql = """
            SELECT column_name, column_id, data_type, data_length, data_precision,
                   data_scale, nullable, data_default
            FROM all_tab_columns
            WHERE owner = :owner AND table_name = :table_name
            ORDER BY column_id
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, {"owner": schema_name.upper(), "table_name": table_name.upper()})
            rows = cur.fetchall()
        pk_cols = self._pk_columns(schema_name, table_name)
        result: list[DiscoveredColumn] = []
        for r in rows:
            native = r[2]
            result.append(
                DiscoveredColumn(
                    name=r[0],
                    ordinal_position=int(r[1] or 0),
                    native_data_type=native,
                    normalized_data_type=normalize_data_type(native),
                    length=int(r[3]) if r[3] is not None else None,
                    precision=int(r[4]) if r[4] is not None else None,
                    scale=int(r[5]) if r[5] is not None else None,
                    nullable=r[6] == "Y",
                    default_value=str(r[7]) if r[7] is not None else None,
                    is_primary_key=r[0] in pk_cols,
                )
            )
        return result

    def _pk_columns(self, schema_name: str, table_name: str) -> set[str]:
        sql = """
            SELECT cols.column_name
            FROM all_constraints cons
            JOIN all_cons_columns cols
              ON cons.constraint_name = cols.constraint_name AND cons.owner = cols.owner
            WHERE cons.constraint_type = 'P'
              AND cons.owner = :owner AND cons.table_name = :table_name
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, {"owner": schema_name.upper(), "table_name": table_name.upper()})
            return {r[0] for r in cur}

    def discover_constraints(self, schema_name: str) -> list[DiscoveredConstraint]:
        sql = """
            SELECT c.constraint_name, c.table_name, c.constraint_type, c.search_condition,
                   cc.column_name, rc.owner, rc.table_name, rcc.column_name
            FROM all_constraints c
            LEFT JOIN all_cons_columns cc
              ON c.owner = cc.owner AND c.constraint_name = cc.constraint_name
             AND cc.position = 1
            LEFT JOIN all_constraints rc
              ON c.r_owner = rc.owner AND c.r_constraint_name = rc.constraint_name
            LEFT JOIN all_cons_columns rcc
              ON rc.owner = rcc.owner AND rc.constraint_name = rcc.constraint_name
             AND rcc.position = 1
            WHERE c.owner = :owner AND c.constraint_type IN ('P', 'R', 'U', 'C')
        """
        type_map = {"P": "PRIMARY_KEY", "R": "FOREIGN_KEY", "U": "UNIQUE", "C": "CHECK"}
        with self._conn.cursor() as cur:
            cur.execute(sql, {"owner": schema_name.upper()})
            rows = cur.fetchall()
        return [
            DiscoveredConstraint(
                schema_name=schema_name,
                table_name=r[1],
                name=r[0],
                constraint_type=type_map.get(r[2], r[2]),
                definition=r[3],
                columns=[r[4]] if r[4] else [],
                referenced_schema=r[5],
                referenced_table=r[6],
                referenced_columns=[r[7]] if r[7] else [],
            )
            for r in rows
        ]

    def discover_indexes(self, schema_name: str) -> list[DiscoveredIndex]:
        sql = """
            SELECT i.index_name, i.table_name, i.uniqueness, i.index_type, ic.column_name
            FROM all_indexes i
            JOIN all_ind_columns ic
              ON i.owner = ic.index_owner AND i.index_name = ic.index_name
            WHERE i.owner = :owner
            ORDER BY i.index_name, ic.column_position
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, {"owner": schema_name.upper()})
            rows = cur.fetchall()
        grouped: dict[str, DiscoveredIndex] = {}
        for name, table, uniq, itype, col in rows:
            if name not in grouped:
                grouped[name] = DiscoveredIndex(
                    schema_name=schema_name,
                    table_name=table,
                    name=name,
                    is_unique=uniq == "UNIQUE",
                    index_type=itype,
                    columns=[],
                )
            grouped[name].columns.append((col, "ASC"))
        return list(grouped.values())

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
            f"{self.quote_identifier(schema_name.upper())}."
            f"{self.quote_identifier(table_name.upper())} "
            f"FETCH FIRST :lim ROWS ONLY"
        )
        with self._conn.cursor() as cur:
            cur.execute(sql, {"lim": limit})
            colnames = [d[0] for d in cur.description]
            return [dict(zip(colnames, row, strict=False)) for row in cur.fetchall()]
