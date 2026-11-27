"""Tiny database layer that works with SQLite (default) and PostgreSQL.

Why not an ORM? The project is SQL-first on purpose: the schema and the analytical
queries are plain, portable SQL so they are easy to read and to explain.

Placeholders:
  * inserts use "?" (converted to %s for PostgreSQL)
  * queries with parameters use ":name" (converted to %(name)s for PostgreSQL)
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

import pandas as pd

_NAMED = re.compile(r"(?<!:):([A-Za-z_]\w*)")


class Database:
    def __init__(self, url: str):
        self.url = url
        if url.startswith("sqlite:///"):
            self.kind = "sqlite"
            self.path = url[len("sqlite:///"):]
        elif url.startswith(("postgresql://", "postgresql+psycopg2://", "postgres://")):
            self.kind = "postgres"
            self.dsn = url.replace("postgresql+psycopg2://", "postgresql://", 1)
        else:
            raise ValueError(
                "Unsupported DATABASE_URL. Use sqlite:///path/to.db or "
                "postgresql://user:password@host:port/dbname"
            )
        self.conn = None

    # ---- connection management -------------------------------------------------
    def connect(self) -> "Database":
        if self.conn is not None:
            return self
        if self.kind == "sqlite":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(self.path, check_same_thread=False)
        else:
            import psycopg2  # imported lazily so SQLite users do not need it

            self.conn = psycopg2.connect(self.dsn)
        return self

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def __enter__(self) -> "Database":
        return self.connect()

    def __exit__(self, *exc: Any) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator["Database"]:
        self.connect()
        try:
            yield self
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # ---- SQL helpers -----------------------------------------------------------
    def _prepare(self, sql: str, params: Any) -> str:
        if self.kind == "sqlite":
            return sql
        if isinstance(params, dict):
            return _NAMED.sub(r"%(\1)s", sql)
        return sql.replace("?", "%s")

    def execute(self, sql: str, params: Any = None) -> None:
        self.connect()
        cur = self.conn.cursor()
        try:
            cur.execute(self._prepare(sql, params), params or ())
        finally:
            cur.close()

    def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> int:
        self.connect()
        rows = list(rows)
        if not rows:
            return 0
        cur = self.conn.cursor()
        try:
            cur.executemany(self._prepare(sql, None), rows)
        finally:
            cur.close()
        return len(rows)

    def run_script(self, script: str) -> None:
        """Execute several ';'-separated statements (used for the schema)."""
        for statement in [s.strip() for s in script.split(";")]:
            if statement:
                self.execute(statement)

    def query_df(self, sql: str, params: Any = None) -> pd.DataFrame:
        self.connect()
        cur = self.conn.cursor()
        try:
            cur.execute(self._prepare(sql, params), params or ())
            columns = [c[0] for c in cur.description]
            rows = cur.fetchall()
        finally:
            cur.close()
        df = pd.DataFrame.from_records(rows, columns=columns)
        for col in df.columns:  # PostgreSQL returns Decimal for numerics
            if df[col].dtype == object:
                try:
                    df[col] = pd.to_numeric(df[col])
                except (ValueError, TypeError):
                    pass
        return df

    def scalar(self, sql: str, params: Any = None) -> Any:
        df = self.query_df(sql, params)
        return None if df.empty else df.iloc[0, 0]

    def table_exists(self, name: str) -> bool:
        if self.kind == "sqlite":
            sql = "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=:n"
        else:
            sql = "SELECT COUNT(*) FROM information_schema.tables WHERE table_name=:n"
        return int(self.scalar(sql, {"n": name}) or 0) > 0
