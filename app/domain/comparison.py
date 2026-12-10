"""Comparación de arquitecturas: métricas de la traza observable de cada patrón.

Reglas puras (sin FastAPI, LangGraph ni base de datos): cómo cuenta cada evento
en las métricas de un patrón y quién gana la comparación.
"""
from dataclasses import asdict, dataclass

STATUS_RUNNING = "running"
STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_TIMEOUT = "timeout"
STATUS_CANCELLED = "cancelled"
FINAL_STATUSES = {STATUS_OK, STATUS_ERROR, STATUS_TIMEOUT, STATUS_CANCELLED}

# Eventos que no son pasos del patrón: no cuentan como «primer evento».
_BOOKKEEPING = {"start", "metrics", "done"}


@dataclass
class PatternMetrics:
    pattern: str
    first_event_ms: int | None = None
    final_ms: int | None = None
    total_ms: int | None = None
    steps: int = 0
    llm_calls: int = 0
    tool_calls: int = 0
    simulated_writes: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    status: str = STATUS_RUNNING

    def record(self, event_type: str, t_ms: int, *, tokens: dict | None = None, simulated: bool = False) -> None:
        if event_type not in _BOOKKEEPING and self.first_event_ms is None:
            self.first_event_ms = t_ms
        if event_type == "node":
            self.steps += 1
        elif event_type == "llm":
            self.llm_calls += 1
            if tokens:
                self.input_tokens += _count(tokens.get("input"))
                self.output_tokens += _count(tokens.get("output"))
        elif event_type == "tool_call":
            self.tool_calls += 1
            if simulated:
                self.simulated_writes += 1
        elif event_type == "final":
            self.final_ms = t_ms

    def finish(self, status: str, t_ms: int) -> None:
        if status not in FINAL_STATUSES:
            raise ValueError("Estado final no admitido.")
        self.status = status
        self.total_ms = t_ms

    @property
    def finished(self) -> bool:
        return self.status in FINAL_STATUSES

    def as_dict(self) -> dict:
        return asdict(self)


def winners(metrics: list[PatternMetrics]) -> dict[str, str | None]:
    """La más rápida y la de menos pasos, solo entre las que terminaron bien."""
    completed = [m for m in metrics if m.status == STATUS_OK and m.total_ms is not None]
    if not completed:
        return {"fastest": None, "fewest_steps": None}
    fastest = min(completed, key=lambda m: m.total_ms)
    fewest = min(completed, key=lambda m: (m.steps, m.total_ms))
    return {"fastest": fastest.pattern, "fewest_steps": fewest.pattern}


def _count(value) -> int:
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError):
        return 0
