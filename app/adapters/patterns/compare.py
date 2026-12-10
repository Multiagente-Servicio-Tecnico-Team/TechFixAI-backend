"""Comparación en vivo de las tres arquitecturas sobre el mismo mensaje.

Cada patrón corre en su propio hilo con un grafo nuevo. Sus repositorios escriben
dentro de una transacción que se deshace al final (modo sin escritura), así que la
base nunca recibe filas de una comparación. Los pasos se observan desde afuera, sin
tocar `app/agents/`:

- nodos, transiciones y decisiones: `graph.stream(..., stream_mode="updates", subgraphs=True)`;
- llamadas al modelo (duración y tokens): un callback de LangChain;
- consultas y escrituras: un repositorio que graba cada llamada antes de delegarla.

Los resúmenes solo muestran valores seguros (identificadores, códigos, montos y
estados); el texto libre se oculta. No se guardan mensajes ni excepciones en logs.
"""
from __future__ import annotations

import itertools
import logging
import queue
import re
import threading
import time
import uuid
from collections.abc import Callable, Mapping
from decimal import Decimal
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

from app.domain.comparison import (
    STATUS_CANCELLED, STATUS_ERROR, STATUS_OK, STATUS_TIMEOUT, PatternMetrics, winners,
)

logger = logging.getLogger(__name__)

Emit = Callable[[str, dict[str, Any]], None]

WRITE_PREFIXES = (
    "create_", "save_", "update_", "accept_", "resolve_", "insert_", "cancel_", "register_",
    "record_", "reserve_", "confirm_", "delete_", "mark_", "set_", "add_", "persist_",
)
# Campos del estado que describen una decisión (valores cortos y enumerados, nunca texto libre).
DECISION_KEYS = (
    "route", "next", "outcome", "request_type", "labor_task_type", "last_agent",
    "ticket_status", "quote_type", "diagnosis_type", "awaiting_quote_confirmation",
)
_SAFE_TEXT = re.compile(r"^[A-Za-z0-9_\-:.]{1,40}$")
_END = "__end__"


class ComparisonBusy(Exception):
    """El administrador ya tiene una comparación en curso."""


class ComparisonCancelled(Exception):
    """La comparación se detuvo (cierre de la pantalla o tiempo agotado)."""


# ----------------------------------------------------------------- resúmenes seguros
def safe_value(value: Any) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, (float, Decimal)):
        return str(value)
    if isinstance(value, str):
        return value if _SAFE_TEXT.fullmatch(value) else "…"
    if isinstance(value, (list, tuple, set)):
        return f"[{len(value)} elementos]"
    if isinstance(value, dict):
        return f"{{{len(value)} campos}}"
    return "…"


def summarize_arguments(args: tuple, kwargs: dict[str, Any]) -> str:
    parts = [f"{key}={safe_value(value)}" for key, value in kwargs.items()]
    if args:
        parts.insert(0, f"{len(args)} valores")
    return ", ".join(parts)[:240] or "sin argumentos"


def summarize_result(result: Any) -> str:
    if result is None:
        return "sin resultado"
    if isinstance(result, dict):
        keys = [key for key in ("id", "code", "status", "total_amount", "total") if key in result]
        if keys:
            return ", ".join(f"{key}={safe_value(result[key])}" for key in keys)
        for key in ("items", "parts", "rows"):
            if isinstance(result.get(key), list):
                return f"{len(result[key])} registros"
        return f"{len(result)} campos"
    if isinstance(result, (list, tuple)):
        return f"{len(result)} registros"
    if isinstance(result, (bool, int, float, Decimal, str)):
        return str(safe_value(result))
    return type(result).__name__


def error_kind(exc: BaseException) -> str:
    """Solo la categoría del error: nunca su texto, que puede contener datos del usuario."""
    name = type(exc).__name__
    module = type(exc).__module__ or ""
    if module.startswith(("groq", "httpx", "openai")) or "RateLimit" in name or "APIError" in name:
        return "llm"
    if module.startswith(("sqlalchemy", "pg8000", "psycopg")):
        return "database"
    return "pattern"


# ------------------------------------------------------- observación desde afuera
class RecordingRepository:
    """Proxy de un repositorio: emite cada llamada pública como herramienta y la delega."""

    def __init__(self, target: Any, source: str, emit: Emit, cancelled: threading.Event) -> None:
        self._target = target
        self._source = source
        self._emit = emit
        self._cancelled = cancelled

    def __getattr__(self, name: str) -> Any:
        attribute = getattr(self._target, name)
        if name.startswith("_") or not callable(attribute):
            return attribute
        simulated = name.startswith(WRITE_PREFIXES)

        def call(*args: Any, **kwargs: Any) -> Any:
            if self._cancelled.is_set():
                raise ComparisonCancelled()
            self._emit("tool_call", {
                "tool": name, "source": self._source, "simulated": simulated,
                "summary": summarize_arguments(args, kwargs),
            })
            started = time.perf_counter()
            try:
                result = attribute(*args, **kwargs)
            except Exception as exc:
                self._emit("tool_result", {
                    "tool": name, "ok": False, "simulated": simulated, "summary": f"error ({error_kind(exc)})",
                    "duration_ms": _elapsed_ms(started),
                })
                raise
            summary = summarize_result(result)
            self._emit("tool_result", {
                "tool": name, "ok": True, "simulated": simulated,
                "summary": f"propuesta, no guardada · {summary}" if simulated else summary,
                "duration_ms": _elapsed_ms(started),
            })
            return result

        return call


class LlmEventHandler(BaseCallbackHandler):
    """Emite cada llamada al modelo con su duración y tokens; no copia prompts ni respuestas."""

    def __init__(self, emit: Emit) -> None:
        self._emit = emit
        self._starts: dict[Any, tuple[float, str | None]] = {}

    def on_chat_model_start(self, serialized: Any, messages: Any, *, run_id: Any, metadata: dict | None = None, **_: Any) -> None:
        self._starts[run_id] = (time.perf_counter(), (metadata or {}).get("langgraph_node"))

    def on_llm_start(self, serialized: Any, prompts: Any, *, run_id: Any, metadata: dict | None = None, **_: Any) -> None:
        self._starts[run_id] = (time.perf_counter(), (metadata or {}).get("langgraph_node"))

    def on_llm_end(self, response: Any, *, run_id: Any, **_: Any) -> None:
        started, node = self._starts.pop(run_id, (None, None))
        self._emit("llm", {
            "node": node, "ok": True, "tokens": _usage(response),
            "duration_ms": _elapsed_ms(started) if started else None,
            "summary": f"llamada al modelo{f' desde {node}' if node else ''}",
        })

    def on_llm_error(self, error: BaseException, *, run_id: Any, **_: Any) -> None:
        started, node = self._starts.pop(run_id, (None, None))
        self._emit("llm", {
            "node": node, "ok": False, "tokens": None,
            "duration_ms": _elapsed_ms(started) if started else None,
            "summary": f"el modelo falló ({error_kind(error)})",
        })


def _usage(response: Any) -> dict[str, int] | None:
    for generations in getattr(response, "generations", None) or []:
        for generation in generations:
            meta = getattr(getattr(generation, "message", None), "usage_metadata", None) or {}
            if meta:
                return {"input": int(meta.get("input_tokens") or 0), "output": int(meta.get("output_tokens") or 0)}
    usage = (getattr(response, "llm_output", None) or {}).get("token_usage") or {}
    if usage:
        return {"input": int(usage.get("prompt_tokens") or 0), "output": int(usage.get("completion_tokens") or 0)}
    return None


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def describe_node(node: str, path: list[str], decision: dict[str, Any]) -> str:
    where = " › ".join([*path, node])
    if decision:
        return f"{where} · " + ", ".join(f"{key}={value}" for key, value in decision.items())
    return where


# ------------------------------------------------------------------ ejecución
def _default_graph_builder(pattern: Any, repository: Any, direct_sales_quotes: Any) -> Any:
    return pattern.build_graph(repository=repository, direct_sales_quotes=direct_sales_quotes)


def _default_service_repository(session_factory: Callable[[], Any]) -> Any:
    from app.database.repository import ServiceRepository

    return ServiceRepository(session_factory=session_factory)


def _default_sales_repository(session_factory: Callable[[], Any]) -> Any:
    from app.adapters.persistence.sales_quotes import SalesQuoteRepositoryAdapter

    return SalesQuoteRepositoryAdapter(session_factory=session_factory)


def _default_sandbox() -> Any:
    from app.adapters.persistence.sandbox_session import postgres_sandbox

    return postgres_sandbox()


class CompareRunner:
    """Arranca comparaciones; una sola en curso por administrador."""

    def __init__(
        self,
        patterns: Mapping[str, Any],
        *,
        timeout_seconds: float = 60.0,
        build_allowance_seconds: float = 30.0,
        sandbox_factory: Callable[[], Any] = _default_sandbox,
        service_repository_factory: Callable[[Callable[[], Any]], Any] = _default_service_repository,
        sales_repository_factory: Callable[[Callable[[], Any]], Any] = _default_sales_repository,
        graph_builder: Callable[[Any, Any, Any], Any] = _default_graph_builder,
    ) -> None:
        self.patterns = dict(patterns)
        self.timeout_seconds = timeout_seconds
        self.build_allowance_seconds = build_allowance_seconds
        self.sandbox_factory = sandbox_factory
        self.service_repository_factory = service_repository_factory
        self.sales_repository_factory = sales_repository_factory
        self.graph_builder = graph_builder
        self._active: set[Any] = set()
        self._active_lock = threading.Lock()

    def start(self, *, message: str, customer_id: int, owner: Any) -> "ComparisonRun":
        with self._active_lock:
            if owner in self._active:
                raise ComparisonBusy()
            self._active.add(owner)
        try:
            return ComparisonRun(self, message=message, customer_id=customer_id, release=lambda: self._release(owner))
        except BaseException:
            self._release(owner)
            raise

    def _release(self, owner: Any) -> None:
        with self._active_lock:
            self._active.discard(owner)


class _PatternClock:
    """Tiempo de un patrón: empieza cuando su grafo está listo (no cuenta la construcción)."""

    def __init__(self) -> None:
        self.started = time.perf_counter()

    def reset(self) -> None:
        self.started = time.perf_counter()

    def ms(self) -> int:
        return _elapsed_ms(self.started)


class ComparisonRun:
    def __init__(self, runner: CompareRunner, *, message: str, customer_id: int, release: Callable[[], None]) -> None:
        self._runner = runner
        self._release = release
        self._events: queue.Queue[dict[str, Any]] = queue.Queue()
        self._seq = itertools.count(1)
        created = time.monotonic()
        self._cancel = {pid: threading.Event() for pid in runner.patterns}
        self._clocks = {pid: _PatternClock() for pid in runner.patterns}
        self._metrics = {pid: PatternMetrics(pid) for pid in runner.patterns}
        self._deadlines = {
            pid: created + runner.timeout_seconds + runner.build_allowance_seconds for pid in runner.patterns
        }
        self._final_status: dict[str, str] = {}
        self._completed = False
        self._released = False
        self._threads = [
            threading.Thread(
                target=self._run_pattern, args=(pid, pattern, message, customer_id),
                name=f"compare-{pid}", daemon=True,
            )
            for pid, pattern in runner.patterns.items()
        ]
        for thread in self._threads:
            thread.start()

    # -- hilos de los patrones ---------------------------------------------------
    def _emitter(self, pattern_id: str) -> Emit:
        clock = self._clocks[pattern_id]

        def emit(event_type: str, payload: dict[str, Any]) -> None:
            self._events.put({"pattern": pattern_id, "type": event_type, "t_ms": clock.ms(), **payload})

        return emit

    def _run_pattern(self, pattern_id: str, pattern: Any, message: str, customer_id: int) -> None:
        emit = self._emitter(pattern_id)
        cancelled = self._cancel[pattern_id]
        sandbox = None
        status = STATUS_ERROR
        try:
            sandbox = self._runner.sandbox_factory()
            repository = RecordingRepository(
                self._runner.service_repository_factory(sandbox.session_factory), "servicio", emit, cancelled,
            )
            sales_quotes = RecordingRepository(
                self._runner.sales_repository_factory(sandbox.session_factory), "cotizaciones", emit, cancelled,
            )
            graph = self._runner.graph_builder(pattern, repository, sales_quotes)
            conversation_id = f"compare-{uuid.uuid4().hex}-{pattern_id}"
            state, config, context = pattern.prepare_invocation(graph, conversation_id, customer_id, message)
            config = {
                **config,
                "callbacks": [LlmEventHandler(emit)],
                "tags": [*config.get("tags", []), "scenario:compare"],
            }
            self._clocks[pattern_id].reset()
            emit("start", {"name": getattr(pattern, "name", pattern_id)})
            extra = {"context": context} if context is not None else {}
            with pattern.trace_context():
                for chunk in graph.stream(state, config, stream_mode="updates", subgraphs=True, **extra):
                    if cancelled.is_set():
                        raise ComparisonCancelled()
                    self._emit_nodes(emit, chunk)
                if cancelled.is_set():
                    raise ComparisonCancelled()
                values = graph.get_state(config).values
            emit("final", self._final_payload(pattern, values))
            status = STATUS_OK
        except ComparisonCancelled:
            status = STATUS_CANCELLED
        except Exception as exc:  # cualquier fallo queda en su columna; los otros patrones siguen
            kind = error_kind(exc)
            logger.warning("Comparison pattern %s failed: %s", pattern_id, type(exc).__name__)
            emit("error", {"summary": kind})
            status = STATUS_ERROR
        finally:
            if sandbox is not None:
                try:
                    sandbox.discard()
                except Exception as exc:  # pragma: no cover - depende del driver
                    logger.error("Comparison sandbox rollback failed: %s", type(exc).__name__)
            emit(_END, {"status": status})

    @staticmethod
    def _emit_nodes(emit: Emit, chunk: Any) -> None:
        namespace, data = chunk if isinstance(chunk, tuple) and len(chunk) == 2 else ((), chunk)
        path = [str(part).split(":", 1)[0] for part in namespace or ()]
        for node, update in (data or {}).items():
            if not isinstance(node, str) or node.startswith("__"):
                continue
            decision = {}
            if isinstance(update, dict):
                decision = {key: safe_value(update[key]) for key in DECISION_KEYS if key in update and update[key] is not None}
            emit("node", {"node": node, "path": path, "decision": decision, "summary": describe_node(node, path, decision)})

    @staticmethod
    def _final_payload(pattern: Any, values: dict[str, Any]) -> dict[str, Any]:
        reply = pattern.to_reply(values)
        payload: dict[str, Any] = {"reply": reply.reply, "saved": False}
        quote = getattr(reply, "quote", None)
        if quote is not None:
            payload["quote"] = {
                "status": quote.status, "total": str(quote.total),
                "lines": [{"label": line.label, "amount": str(line.amount)} for line in quote.lines],
            }
        ticket = getattr(reply, "ticket", None)
        if ticket is not None:
            payload["ticket"] = {"code": ticket.code, "status": ticket.status}
        return payload

    # -- consumo desde el endpoint -------------------------------------------------
    def next_events(self, wait_seconds: float = 0.5) -> list[dict[str, Any]] | None:
        """Eventos listos para enviar; `None` cuando la comparación terminó."""
        if self._completed:
            return None
        ready: list[dict[str, Any]] = []
        try:
            first = self._events.get(timeout=wait_seconds)
            ready.extend(self._accept(first))
            while True:
                ready.extend(self._accept(self._events.get_nowait()))
        except queue.Empty:
            pass
        ready.extend(self._check_deadlines())
        if len(self._final_status) == len(self._metrics) and not self._completed:
            self._completed = True
            ready.append(self._stamp({
                "pattern": None, "type": "done", "t_ms": None,
                "winners": winners(list(self._metrics.values())),
                "metrics": [m.as_dict() for m in self._metrics.values()],
            }))
            self._release_once()
        return ready

    def _accept(self, event: dict[str, Any]) -> list[dict[str, Any]]:
        pattern_id = event["pattern"]
        if pattern_id in self._final_status:
            return []  # el patrón ya se cerró (tiempo agotado o cancelado): se ignora lo tardío
        metrics = self._metrics[pattern_id]
        if event["type"] == _END:
            return self._finish(pattern_id, event["status"], event["t_ms"])
        if event["type"] == "start":
            self._deadlines[pattern_id] = time.monotonic() + self._runner.timeout_seconds
        metrics.record(event["type"], event["t_ms"], tokens=event.get("tokens"), simulated=bool(event.get("simulated")))
        return [self._stamp(event)]

    def _finish(self, pattern_id: str, status: str, t_ms: int) -> list[dict[str, Any]]:
        self._final_status[pattern_id] = status
        metrics = self._metrics[pattern_id]
        metrics.finish(status, t_ms)
        return [self._stamp({"pattern": pattern_id, "type": "metrics", "t_ms": t_ms, "metrics": metrics.as_dict()})]

    def _check_deadlines(self) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        now = time.monotonic()
        for pattern_id, deadline in self._deadlines.items():
            if pattern_id in self._final_status or now < deadline:
                continue
            self._cancel[pattern_id].set()
            t_ms = self._clocks[pattern_id].ms()
            events.append(self._stamp({"pattern": pattern_id, "type": "error", "t_ms": t_ms, "summary": "timeout"}))
            events.extend(self._finish(pattern_id, STATUS_TIMEOUT, t_ms))
        return events

    def _stamp(self, event: dict[str, Any]) -> dict[str, Any]:
        return {**event, "seq": next(self._seq)}

    def cancel(self) -> None:
        """Detiene las ejecuciones en curso; sus transacciones se deshacen en cada hilo."""
        for event in self._cancel.values():
            event.set()
        self._release_once()

    def _release_once(self) -> None:
        if not self._released:
            self._released = True
            self._release()

    def join(self, timeout: float = 5.0) -> None:
        for thread in self._threads:
            thread.join(timeout)
