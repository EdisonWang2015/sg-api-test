from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pymysql

from .config import Settings


class Database:
    def __init__(self, settings: Settings):
        self._settings = settings

    @contextmanager
    def connect(self):
        conn = pymysql.connect(
            host=self._settings.db_host,
            port=self._settings.db_port,
            user=self._settings.db_user,
            password=self._settings.db_password,
            database=self._settings.db_name,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
        try:
            yield conn
        finally:
            conn.close()

    def query_one(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params or ())
                return cursor.fetchone()

    def query_all(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params or ())
                return list(cursor.fetchall())

    def execute(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
        with self.connect() as conn:
            with conn.cursor() as cursor:
                affected = cursor.execute(sql, params or ())
            conn.commit()
        return affected

    def execute_many(self, sql: str, params_list: Iterable[Tuple[Any, ...]]) -> int:
        with self.connect() as conn:
            with conn.cursor() as cursor:
                affected = cursor.executemany(sql, list(params_list))
            conn.commit()
        return affected

    def execute_script(self, script: str) -> None:
        statements = _split_sql_statements(script)
        if not statements:
            return
        with self.connect() as conn:
            with conn.cursor() as cursor:
                for stmt in statements:
                    cursor.execute(stmt)
            conn.commit()


def _split_sql_statements(script: str) -> List[str]:
    statements: List[str] = []
    buff: List[str] = []
    for raw_line in script.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("--") or line.startswith("#"):
            continue
        buff.append(raw_line)
        if line.endswith(";"):
            stmt = "\n".join(buff).strip()
            if stmt:
                statements.append(stmt)
            buff = []
    # trailing statement without semicolon
    if buff:
        stmt = "\n".join(buff).strip()
        if stmt:
            statements.append(stmt)
    return statements
