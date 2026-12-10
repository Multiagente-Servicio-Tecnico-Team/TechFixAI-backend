"""Sesiones de base de datos que nunca guardan: el modo comparación las deshace al terminar.

Una ejecución abre una conexión y una transacción externa. Cada sesión que pide el
repositorio se une a ella con un SAVEPOINT (`join_transaction_mode="create_savepoint"`),
así que sus `commit()` solo liberan el savepoint. Al final, `discard()` revierte la
transacción externa y la base queda exactamente como estaba.
"""
from threading import RLock
from typing import Any

from sqlalchemy.orm import Session


class _SerializedSession(Session):
    """Las sesiones de una ejecución comparten conexión: se usan de a una."""

    def __init__(self, *args: Any, sandbox_lock: RLock, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._sandbox_lock = sandbox_lock

    def __enter__(self) -> "_SerializedSession":
        self._sandbox_lock.acquire()
        try:
            return super().__enter__()
        except BaseException:
            self._sandbox_lock.release()
            raise

    def __exit__(self, *exc_info: Any) -> None:
        try:
            super().__exit__(*exc_info)
        finally:
            self._sandbox_lock.release()


class RollbackSandbox:
    def __init__(self, engine: Any) -> None:
        self._connection = engine.connect()
        self._transaction = self._connection.begin()
        self._lock = RLock()
        self._discarded = False

    def session_factory(self) -> Session:
        if self._discarded:
            raise RuntimeError("La ejecución de comparación ya terminó.")
        return _SerializedSession(
            bind=self._connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            sandbox_lock=self._lock,
        )

    def discard(self) -> None:
        """Revierte todo lo que hizo la ejecución y libera la conexión (idempotente)."""
        if self._discarded:
            return
        self._discarded = True
        try:
            if self._transaction.is_active:
                self._transaction.rollback()
        finally:
            self._connection.close()


def postgres_sandbox() -> RollbackSandbox:
    from app.database.connection import get_engine

    return RollbackSandbox(get_engine())
