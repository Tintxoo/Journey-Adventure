from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any

from .crear_db_mysql import crear_base_datos_mysql
from .repositorio_sqlite import RepositorioSQLite


class _FilaMySQL(dict[str, Any]):
    def __getitem__(self, clave: str | int) -> Any:
        if isinstance(clave, int):
            return tuple(self.values())[clave]
        return super().__getitem__(clave)


class _CursorMySQL:
    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor
        self.lastrowid = cursor.lastrowid
        self.rowcount = cursor.rowcount
        self._tiene_filas = cursor.with_rows
        if not self._tiene_filas:
            cursor.close()

    def fetchone(self) -> _FilaMySQL | None:
        fila = self._cursor.fetchone()
        self._cursor.close()
        return _FilaMySQL(fila) if fila is not None else None

    def fetchall(self) -> list[_FilaMySQL]:
        try:
            return [_FilaMySQL(fila) for fila in self._cursor.fetchall()]
        finally:
            self._cursor.close()


class _ConexionMySQL:
    def __init__(self, conexion: Any) -> None:
        self._conexion = conexion

    def execute(
        self,
        sentencia: str,
        parametros: Sequence[Any] = (),
    ) -> _CursorMySQL:
        if sentencia.strip().upper() == "BEGIN IMMEDIATE":
            sentencia = "START TRANSACTION"
        cursor = self._conexion.cursor(dictionary=True, buffered=True)
        try:
            cursor.execute(sentencia.replace("?", "%s"), tuple(parametros))
        except Exception:
            cursor.close()
            raise
        return _CursorMySQL(cursor)

    def commit(self) -> None:
        self._conexion.commit()

    def rollback(self) -> None:
        self._conexion.rollback()

    def close(self) -> None:
        self._conexion.close()


class RepositorioMySQL(RepositorioSQLite):
    """Repositorio MySQL con las mismas operaciones que el repositorio SQLite."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 3306,
        user: str = "root",
        password: str = "",
        database: str = "journey_adventure",
    ) -> None:
        conexion = crear_base_datos_mysql(host, port, user, password, database)
        self._conexion = _ConexionMySQL(conexion)
        self._transaccion_activa = False

    def __enter__(self) -> "RepositorioMySQL":
        return self

    @staticmethod
    def _codificar(valor: Any) -> Any:
        if isinstance(valor, datetime):
            if valor.tzinfo is not None:
                valor = valor.astimezone(timezone.utc).replace(tzinfo=None)
            return valor.isoformat(sep=" ")
        return RepositorioSQLite._codificar(valor)