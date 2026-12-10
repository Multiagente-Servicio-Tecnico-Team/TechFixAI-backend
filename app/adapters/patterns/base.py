"""Adaptador base de los patrones LangGraph (método plantilla).

Cada patrón conserva su grafo y su estado propios en `app/agents/`; el adaptador
los presenta a la aplicación con el puerto `ChatPattern`: arma el estado inicial,
invoca el grafo con el `thread_id` de la conversación, traduce los errores
técnicos y convierte el estado final en un `PatternReply` común.
"""
import logging
import re
from collections.abc import Callable
from contextlib import AbstractContextManager
from threading import RLock
from typing import Any

from groq import APIError as GroqAPIError
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.adapters.llm.tracing import get_trace_context
from app.adapters.llm.model_factory import model_profile
from app.application.errors import PatternFailure, StorageUnavailable
from app.application.prompts import build_system_prompt
from app.domain.chat import PatternReply
from app.settings import Settings, load_settings

logger = logging.getLogger(__name__)

GraphFactory = Callable[[], Any]
TraceContextFactory = Callable[[], AbstractContextManager[None]]
PATTERN_ERRORS = (OutputParserException, ValidationError, ValueError, LookupError, RuntimeError)


class GraphPattern:
    id: str = ""
    name: str = ""
    supports_quotes: bool = True

    def __init__(
        self,
        graph_factory: GraphFactory | None = None,
        trace_context_factory: TraceContextFactory | None = None,
        settings_factory: Callable[[], Settings] = load_settings,
    ) -> None:
        self._graph_factory = graph_factory or self.build_graph
        self._settings_factory = settings_factory
        self._trace_context_factory = trace_context_factory or (lambda: get_trace_context(settings_factory()))
        self._graph: Any = None
        self._lock = RLock()

    # Lo que cambia entre patrones -------------------------------------------------
    def build_graph(self, **dependencies: Any) -> Any:
        """Construye el grafo; `dependencies` (p. ej. `repository`) llega tal cual al constructor del patrón."""
        raise NotImplementedError

    def initial_state(self, customer_id: int, message: HumanMessage) -> dict[str, Any]:
        raise NotImplementedError

    def prepare(self, graph: Any, state: dict[str, Any], config: dict[str, Any]) -> None:
        """Ajustes previos a la invocación (por defecto, ninguno)."""

    def invocation_context(self, *, conversation_id: str, customer_id: int) -> dict[str, Any] | None:
        """Trusted per-call values; never copied from chat text or graph state."""
        return None

    def to_reply(self, result: dict[str, Any]) -> PatternReply:
        raise NotImplementedError

    # Flujo común ------------------------------------------------------------------
    def graph(self) -> Any:
        with self._lock:
            if self._graph is None:
                self._graph = self._graph_factory()
            return self._graph

    def config(self, conversation_id: str) -> dict[str, Any]:
        settings = self._settings_factory()
        return {
            "configurable": {"thread_id": conversation_id},
            "run_name": f"techfix-{self.id}",
            "tags": ["service-chat", f"pattern:{self.id}", "scenario:interactive"],
            "metadata": {
                "pattern_id": self.id,
                "scenario_id": "interactive",
                "model_profile_id": (
                    model_profile(settings).identifier
                    if settings.groq_model
                    else "unconfigured"
                ),
            },
        }

    def prepare_invocation(
        self, graph: Any, conversation_id: str, customer_id: int, message: str,
        *, actor_user_id: int | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]:
        """Estado inicial, configuración y contexto de una invocación (común a `reply` y a la comparación)."""
        state = self.initial_state(customer_id, HumanMessage(content=message))
        if actor_user_id is not None:
            state["actor_user_id"] = actor_user_id
        policy = SystemMessage(
            id=f"techfix-role-policy-{self.id}",
            content=build_system_prompt(role="CUSTOMER", pattern_id=self.id),
        )
        state_messages = state.get("messages")
        if not isinstance(state_messages, list):
            raise ValueError("El estado del patrón no contiene una lista de mensajes.")
        state["messages"] = [policy, *state_messages]
        config = self.config(conversation_id)
        self.prepare(graph, state, config)
        context = self.invocation_context(conversation_id=conversation_id, customer_id=customer_id)
        return state, config, context

    def trace_context(self) -> AbstractContextManager[None]:
        return self._trace_context_factory()

    def reply(
        self, conversation_id: str, customer_id: int, message: str,
        *, actor_user_id: int | None = None,
    ) -> PatternReply:
        try:
            graph = self.graph()
            state, config, context = self.prepare_invocation(
                graph, conversation_id, customer_id, message, actor_user_id=actor_user_id,
            )
            with self._trace_context_factory():
                result = graph.invoke(state, config=config, **({"context": context} if context is not None else {}))
            return self.to_reply(result)
        except (SQLAlchemyError, OSError) as exc:
            logger.error(
                "Pattern database or storage operation failed: %s; SQLSTATE=%s",
                type(exc).__name__,
                _safe_sqlstate(exc),
            )
            raise StorageUnavailable() from exc
        except GroqAPIError as exc:
            logger.error("Groq request failed: %s", type(exc).__name__)
            raise PatternFailure("llm") from exc
        except PATTERN_ERRORS as exc:
            logger.error("Pattern processing failed: %s", type(exc).__name__)
            raise PatternFailure("pattern") from exc


def last_message_text(result: dict[str, Any]) -> str:
    """Texto del último mensaje del agente; el patrón debe terminar con una respuesta."""
    messages = result.get("messages", [])
    if messages and isinstance(messages[-1], AIMessage):
        content = messages[-1].content
        if isinstance(content, str) and content.strip():
            return content
    if messages and isinstance(messages[-1].content, str):
        return messages[-1].content
    raise ValueError("El patrón no produjo una respuesta de chat.")


def _safe_sqlstate(exc: BaseException) -> str:
    """Solo el código SQLSTATE de PostgreSQL (cinco caracteres), nunca el mensaje."""
    origin = getattr(exc, "orig", None)
    sqlstate = getattr(origin, "sqlstate", None) or getattr(origin, "pgcode", None)
    # pg8000 stores PostgreSQL diagnostics in args[0], unlike psycopg drivers.
    # Read only SQLSTATE; messages/details may contain user data.
    if not sqlstate:
        args = getattr(origin, "args", ())
        if args and isinstance(args[0], dict):
            sqlstate = args[0].get("C")
    if isinstance(sqlstate, str) and re.fullmatch(r"[0-9A-Z]{5}", sqlstate):
        return sqlstate
    return "unavailable"
