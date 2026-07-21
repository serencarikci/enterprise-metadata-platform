
from __future__ import annotations

from typing import Any

import psycopg
from psycopg.rows import dict_row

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


class PostgreSQLConnector(BaseConnector):
    database_type = DatabaseType.POSTGRESQL.value

    def connect(self) -> None:
        try:
            self._conn = psycopg.connect(
                host=self.config.host,
                port=self.config.port,
                dbname=self.config.database,
                user=self.config.username,
                password=self.config.password,
                sslmode="require" if self.config.ssl_enabled else "prefer",
                connect_timeout=10,
                row_factory=dict_row,
            )
        except psycopg.OperationalError as exc:
            msg = str(exc).lower()
            if "password" in msg or "authentication" in msg:
                raise AuthenticationFailureError("PostgreSQL authentication failed") from exc
            raise ConnectionError_(f"Unable to connect to PostgreSQL: {exc}") from exc

    def test_connection(self) -> dict[str, Any]:
        self.connect()
        try:
            with self._conn.cursor() as cur:
                cur.execute("SELECT version() AS version, current_database() AS database")
                row = cur.fetchone()
            return {
                "success": True,
                "database_type": self.database_type,
                "database": row["database"],
                "server_version": row["version"],
            }
        finally:
            self.close()

    def quote_identifier(self, name: str) -> str:
        return '"' + name.replace('"', '""') + '"'

    def discover_schemas(self) -> list[DiscoveredSchema]:
        sql = """
            SELECT n.nspname AS name,
                   pg_catalog.pg_get_userbyid(n.nspowner) AS owner_name,
                   obj_description(n.oid, 'pg_namespace') AS description
            FROM pg_catalog.pg_namespace n
            WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
              AND n.nspname NOT LIKE 'pg_temp%'
              AND n.nspname NOT LIKE 'pg_toast_temp%'
            ORDER BY n.nspname
        """
        with self._conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
        return [
            DiscoveredSchema(
                name=r["name"],
                catalog_name=self.config.database,
                description=r["description"],
                owner_name=r["owner_name"],
            )
            for r in rows
        ]

    def discover_tables(self, schema_name: str) -> list[DiscoveredTable]:
        sql = """
            SELECT c.relname AS name,
                   CASE c.relkind
                     WHEN 'r' THEN 'TABLE'
                     WHEN 'p' THEN 'TABLE'
                     WHEN 'v' THEN 'VIEW'
                     WHEN 'm' THEN 'MATERIALIZED_VIEW'
                     ELSE 'TABLE'
                   END AS asset_type,
                   obj_description(c.oid, 'pg_class') AS description,
                   COALESCE(s.n_live_tup, c.reltuples)::bigint AS estimated_row_count,
                   CASE WHEN c.relkind IN ('v', 'm')
                        THEN pg_get_viewdef(c.oid, true)
                        ELSE NULL END AS view_definition
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_stat_user_tables s ON s.relid = c.oid
            WHERE n.nspname = %s
              AND c.relkind IN ('r', 'p', 'v', 'm')
            ORDER BY c.relname
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            rows = cur.fetchall()
        tables: list[DiscoveredTable] = []
        for r in rows:
            tables.append(
                DiscoveredTable(
                    schema_name=schema_name,
                    name=r["name"],
                    asset_type=r["asset_type"],
                    description=r["description"],
                    estimated_row_count=int(r["estimated_row_count"] or 0),
                    view_definition=r["view_definition"],
                    columns=self.discover_columns(schema_name, r["name"]),
                )
            )
        return tables

    def discover_columns(self, schema_name: str, table_name: str) -> list[DiscoveredColumn]:
        sql = """
            SELECT a.attname AS name,
                   a.attnum AS ordinal_position,
                   pg_catalog.format_type(a.atttypid, a.atttypmod) AS native_data_type,
                   NOT a.attnotnull AS nullable,
                   pg_get_expr(ad.adbin, ad.adrelid) AS default_value,
                   col_description(a.attrelid, a.attnum) AS description,
                   CASE WHEN t.typcategory = 'N' THEN
                     CASE WHEN a.atttypmod > 0 THEN ((a.atttypmod - 4) >> 16) & 65535 ELSE NULL END
                   ELSE NULL END AS precision,
                   CASE WHEN t.typcategory = 'N' THEN
                     CASE WHEN a.atttypmod > 0 THEN (a.atttypmod - 4) & 65535 ELSE NULL END
                   ELSE NULL END AS scale,
                   CASE WHEN t.typcategory = 'S' AND a.atttypmod > 0
                        THEN a.atttypmod - 4 ELSE NULL END AS length,
                   EXISTS (
                     SELECT 1 FROM pg_index i
                     WHERE i.indrelid = a.attrelid AND i.indisprimary
                       AND a.attnum = ANY(i.indkey)
                   ) AS is_primary_key,
                   EXISTS (
                     SELECT 1 FROM pg_constraint c
                     WHERE c.conrelid = a.attrelid AND c.contype = 'f'
                       AND a.attnum = ANY(c.conkey)
                   ) AS is_foreign_key,
                   EXISTS (
                     SELECT 1 FROM pg_constraint c
                     WHERE c.conrelid = a.attrelid AND c.contype = 'u'
                       AND a.attnum = ANY(c.conkey)
                   ) AS is_unique
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_type t ON t.oid = a.atttypid
            LEFT JOIN pg_attrdef ad ON ad.adrelid = a.attrelid AND ad.adnum = a.attnum
            WHERE n.nspname = %s AND c.relname = %s
              AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY a.attnum
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name, table_name))
            rows = cur.fetchall()
        result: list[DiscoveredColumn] = []
        for r in rows:
            native = r["native_data_type"]
            result.append(
                DiscoveredColumn(
                    name=r["name"],
                    ordinal_position=r["ordinal_position"],
                    native_data_type=native,
                    normalized_data_type=normalize_data_type(native.split("(")[0]),
                    length=r["length"],
                    precision=r["precision"],
                    scale=r["scale"],
                    nullable=bool(r["nullable"]),
                    default_value=r["default_value"],
                    description=r["description"],
                    is_primary_key=bool(r["is_primary_key"]),
                    is_foreign_key=bool(r["is_foreign_key"]),
                    is_unique=bool(r["is_unique"]),
                )
            )
        return result

    def discover_constraints(self, schema_name: str) -> list[DiscoveredConstraint]:
        sql = """
            SELECT con.conname AS name,
                   n.nspname AS schema_name,
                   rel.relname AS table_name,
                   CASE con.contype
                     WHEN 'p' THEN 'PRIMARY_KEY'
                     WHEN 'f' THEN 'FOREIGN_KEY'
                     WHEN 'u' THEN 'UNIQUE'
                     WHEN 'c' THEN 'CHECK'
                     ELSE con.contype::text
                   END AS constraint_type,
                   pg_get_constraintdef(con.oid) AS definition,
                   ARRAY(
                     SELECT a.attname FROM unnest(con.conkey) WITH ORDINALITY AS k(attnum, ord)
                     JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.attnum
                     ORDER BY k.ord
                   ) AS columns,
                   fn.nspname AS referenced_schema,
                   frel.relname AS referenced_table,
                   CASE WHEN con.contype = 'f' THEN ARRAY(
                     SELECT a.attname FROM unnest(con.confkey) WITH ORDINALITY AS k(attnum, ord)
                     JOIN pg_attribute a ON a.attrelid = con.confrelid AND a.attnum = k.attnum
                     ORDER BY k.ord
                   ) ELSE NULL END AS referenced_columns
            FROM pg_constraint con
            JOIN pg_class rel ON rel.oid = con.conrelid
            JOIN pg_namespace n ON n.oid = rel.relnamespace
            LEFT JOIN pg_class frel ON frel.oid = con.confrelid
            LEFT JOIN pg_namespace fn ON fn.oid = frel.relnamespace
            WHERE n.nspname = %s
            ORDER BY rel.relname, con.conname
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            rows = cur.fetchall()
        return [
            DiscoveredConstraint(
                schema_name=r["schema_name"],
                table_name=r["table_name"],
                name=r["name"],
                constraint_type=r["constraint_type"],
                definition=r["definition"],
                columns=list(r["columns"] or []),
                referenced_schema=r["referenced_schema"],
                referenced_table=r["referenced_table"],
                referenced_columns=list(r["referenced_columns"] or [])
                if r["referenced_columns"]
                else [],
            )
            for r in rows
        ]

    def discover_indexes(self, schema_name: str) -> list[DiscoveredIndex]:
        sql = """
            SELECT n.nspname AS schema_name,
                   t.relname AS table_name,
                   i.relname AS name,
                   ix.indisunique AS is_unique,
                   am.amname AS index_type,
                   pg_get_indexdef(ix.indexrelid) AS definition,
                   ARRAY(
                     SELECT a.attname
                     FROM unnest(ix.indkey) WITH ORDINALITY AS k(attnum, ord)
                     JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
                     WHERE k.attnum > 0
                     ORDER BY k.ord
                   ) AS columns
            FROM pg_index ix
            JOIN pg_class i ON i.oid = ix.indexrelid
            JOIN pg_class t ON t.oid = ix.indrelid
            JOIN pg_namespace n ON n.oid = t.relnamespace
            JOIN pg_am am ON am.oid = i.relam
            WHERE n.nspname = %s AND NOT ix.indisprimary
            ORDER BY t.relname, i.relname
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            rows = cur.fetchall()
        result: list[DiscoveredIndex] = []
        for r in rows:
            cols = [(c, "ASC") for c in (r["columns"] or [])]
            result.append(
                DiscoveredIndex(
                    schema_name=r["schema_name"],
                    table_name=r["table_name"],
                    name=r["name"],
                    is_unique=bool(r["is_unique"]),
                    index_type=r["index_type"],
                    definition=r["definition"],
                    columns=cols,
                )
            )
        return result

    def get_view_dependencies(self, schema_name: str) -> list[dict[str, str]]:
        sql = """
            SELECT DISTINCT
                   nv.nspname AS view_schema,
                   v.relname AS view_name,
                   nt.nspname AS ref_schema,
                   t.relname AS ref_name
            FROM pg_rewrite r
            JOIN pg_class v ON v.oid = r.ev_class
            JOIN pg_namespace nv ON nv.oid = v.relnamespace
            JOIN pg_depend d ON d.objid = r.oid AND d.deptype = 'n'
            JOIN pg_class t ON t.oid = d.refobjid
            JOIN pg_namespace nt ON nt.oid = t.relnamespace
            WHERE v.relkind IN ('v', 'm')
              AND t.relkind IN ('r', 'p', 'v', 'm')
              AND nv.nspname = %s
              AND NOT (nv.nspname = nt.nspname AND v.relname = t.relname)
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, (schema_name,))
            return list(cur.fetchall())

    def get_sample_rows(
        self,
        schema_name: str,
        table_name: str,
        columns: list[str],
        limit: int,
    ) -> list[dict[str, Any]]:
        if not columns:
            return []
        quoted_cols = ", ".join(self.quote_identifier(c) for c in columns)
        qualified = (
            f"{self.quote_identifier(schema_name)}.{self.quote_identifier(table_name)}"
        )
        sql = f"SELECT {quoted_cols} FROM {qualified} LIMIT %s"
        with self._conn.cursor() as cur:
            cur.execute(sql, (limit,))
            rows = cur.fetchall()
        if not rows:
            try:
                sql_ts = (
                    f"SELECT {quoted_cols} FROM {qualified} "
                    f"TABLESAMPLE SYSTEM (25) LIMIT %s"
                )
                with self._conn.cursor() as cur:
                    cur.execute(sql_ts, (limit,))
                    rows = cur.fetchall()
            except Exception:
                rows = []
        return [dict(r) for r in rows]
