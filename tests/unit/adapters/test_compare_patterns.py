"""Comparación en vivo de arquitecturas: eventos, aislamiento de fallos, modo sin escritura y acceso."""
import time
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.pool import StaticPool

from app.adapters.api.chat_compare import create_compare_router
from app.adapters.patterns.compare import (
    ComparisonBusy, CompareRunner, safe_value, summarize_arguments, summarize_result,
)
from app.adapters.persistence.sandbox_session import RollbackSandbox
from app.domain.comparison import PatternMetrics, winners


# --------------------------------------------------------------------- dobles de prueba
class FakeRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def find_parts(self, *, category):
        return [{"id": 1}, {"id": 2}]

    def create_ticket(self, *, customer_id, title):
        return {"id": 99, "code": "TCK-TEST", "status": "IN_DIAGNOSIS"}


class FakeSandbox:
    def __init__(self, registry):
        self.discarded = False
        registry.append(self)

    def session_factory(self):  # pragma: no cover - el repositorio falso no la usa
        return None

    def discard(self):
        self.discarded = True


class FakeGraph:
    def __init__(self, repository, *, fail=False, delay=0.0):
        self.repository = repository
        self.fail = fail
        self.delay = delay

    def stream(self, state, config, **_):
        yield ((), {"reception_agent": {"route": "service", "request_type": "REPAIR", "messages": ["texto libre"]}})
        if self.delay:
            time.sleep(self.delay)
        self.repository.find_parts(category="RAM")
        if self.fail:
            raise RuntimeError("detalle interno con datos del cliente")
        self.repository.create_ticket(customer_id=7, title="mi laptop se apaga sola")
        yield (("technical_team:abc123",), {"technical_support_agent": {"outcome": "awaiting_confirmation"}})

    def get_state(self, config):
        return SimpleNamespace(values={"answer": "Respuesta de prueba"})


class FakePattern:
    def __init__(self, pattern_id):
        self.id = pattern_id
        self.name = pattern_id.title()

    def prepare_invocation(self, graph, conversation_id, customer_id, message):
        return {"messages": [message]}, {"configurable": {"thread_id": conversation_id}, "tags": []}, None

    def trace_context(self):
        return nullcontext()

    def to_reply(self, values):
        return SimpleNamespace(reply=values["answer"], quote=None, ticket=None)


def make_runner(*, failing=(), slow=(), timeout=5.0, sandboxes=None):
    sandboxes = sandboxes if sandboxes is not None else []
    patterns = {pid: FakePattern(pid) for pid in ("hierarchical", "orchestrator", "decentralized")}
    return CompareRunner(
        patterns,
        timeout_seconds=timeout,
        build_allowance_seconds=timeout,
        sandbox_factory=lambda: FakeSandbox(sandboxes),
        service_repository_factory=FakeRepository,
        sales_repository_factory=FakeRepository,
        graph_builder=lambda pattern, repo, sales: FakeGraph(
            repo, fail=pattern.id in failing, delay=2.0 if pattern.id in slow else 0.0,
        ),
    )


def collect(run, limit_seconds=10.0):
    events, deadline = [], time.monotonic() + limit_seconds
    while time.monotonic() < deadline:
        batch = run.next_events(0.1)
        if batch is None:
            return events
        events.extend(batch)
    raise AssertionError("La comparación no terminó a tiempo.")


def by_pattern(events, pattern):
    return [e for e in events if e["pattern"] == pattern]


# ------------------------------------------------------------------------------ pruebas
def test_each_pattern_streams_steps_tools_final_and_metrics():
    run = make_runner().start(message="Hola", customer_id=7, owner=1)
    events = collect(run)

    for pattern in ("hierarchical", "orchestrator", "decentralized"):
        types = [e["type"] for e in by_pattern(events, pattern)]
        assert types[0] == "start"
        assert types.count("node") == 2
        assert types.count("tool_call") == 2 and types.count("tool_result") == 2
        assert types[-2:] == ["final", "metrics"]
        metrics = by_pattern(events, pattern)[-1]["metrics"]
        assert metrics["status"] == "ok" and metrics["steps"] == 2
        assert metrics["tool_calls"] == 2 and metrics["simulated_writes"] == 1

    assert events[-1]["type"] == "done"
    assert events[-1]["winners"]["fastest"] in {"hierarchical", "orchestrator", "decentralized"}
    assert [e["seq"] for e in events] == sorted(e["seq"] for e in events)


def test_writes_are_marked_simulated_and_summaries_hide_free_text():
    events = collect(make_runner().start(message="Hola", customer_id=7, owner=1))
    write_call = next(e for e in events if e["type"] == "tool_call" and e["tool"] == "create_ticket")
    write_result = next(e for e in events if e["type"] == "tool_result" and e["tool"] == "create_ticket")

    assert write_call["simulated"] is True
    assert "mi laptop" not in write_call["summary"] and "title=…" in write_call["summary"]
    assert write_result["summary"].startswith("propuesta, no guardada")
    node = next(e for e in events if e["type"] == "node" and e["node"] == "technical_support_agent")
    assert node["path"] == ["technical_team"] and node["decision"] == {"outcome": "awaiting_confirmation"}
    assert all("texto libre" not in str(e) for e in events)


def test_a_failing_pattern_does_not_stop_the_others_and_hides_the_exception():
    events = collect(make_runner(failing={"orchestrator"}).start(message="Hola", customer_id=7, owner=1))

    error = next(e for e in by_pattern(events, "orchestrator") if e["type"] == "error")
    assert error["summary"] == "pattern"
    assert "detalle interno" not in str(events)
    assert by_pattern(events, "orchestrator")[-1]["metrics"]["status"] == "error"
    assert by_pattern(events, "hierarchical")[-1]["metrics"]["status"] == "ok"
    assert by_pattern(events, "decentralized")[-1]["metrics"]["status"] == "ok"
    assert events[-1]["winners"]["fastest"] != "orchestrator"


def test_a_slow_pattern_times_out_while_the_others_finish():
    events = collect(make_runner(slow={"decentralized"}, timeout=0.5).start(message="Hola", customer_id=7, owner=1))

    slow = by_pattern(events, "decentralized")
    assert any(e["type"] == "error" and e["summary"] == "timeout" for e in slow)
    assert slow[-1]["metrics"]["status"] == "timeout"
    assert by_pattern(events, "hierarchical")[-1]["metrics"]["status"] == "ok"
    assert events[-1]["type"] == "done"


def test_cancel_stops_the_runs_and_discards_every_sandbox():
    sandboxes = []
    run = make_runner(slow={"hierarchical", "orchestrator", "decentralized"}, sandboxes=sandboxes).start(
        message="Hola", customer_id=7, owner=1,
    )
    time.sleep(0.2)
    run.cancel()
    run.join(timeout=5)

    assert len(sandboxes) == 3 and all(s.discarded for s in sandboxes)


def test_one_comparison_at_a_time_per_admin():
    runner = make_runner(slow={"hierarchical"})
    run = runner.start(message="Hola", customer_id=7, owner=1)
    with pytest.raises(ComparisonBusy):
        runner.start(message="Otra", customer_id=7, owner=1)
    other_admin = runner.start(message="Hola", customer_id=8, owner=2)
    run.cancel()
    other_admin.cancel()
    assert runner.start(message="De nuevo", customer_id=7, owner=1) is not None


def test_safe_summaries_keep_codes_and_amounts_but_not_free_text():
    assert safe_value("TCK-5857CE27AD86") == "TCK-5857CE27AD86"
    assert safe_value("mi laptop se apaga sola cuando juego") == "…"
    assert summarize_arguments((), {"customer_id": 7, "notes": "texto con datos"}) == "customer_id=7, notes=…"
    assert summarize_result({"id": 3, "code": "Q-1", "status": "PROPOSED", "notes": "x"}) == "id=3, code=Q-1, status=PROPOSED"
    assert summarize_result([1, 2, 3]) == "3 registros"


def test_sandbox_rolls_back_committed_writes():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})

    # pysqlite necesita esta receta de SQLAlchemy para respetar BEGIN y SAVEPOINT (PostgreSQL no).
    @event.listens_for(engine, "connect")
    def _no_driver_transactions(dbapi_connection, _record):
        dbapi_connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def _explicit_begin(connection):
        connection.exec_driver_sql("BEGIN")

    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE tickets (id INTEGER PRIMARY KEY, code TEXT)"))

    sandbox = RollbackSandbox(engine)
    with sandbox.session_factory() as session:
        session.execute(text("INSERT INTO tickets (code) VALUES ('TCK-1')"))
        session.commit()
    with sandbox.session_factory() as session:
        assert session.execute(text("SELECT count(*) FROM tickets")).scalar() == 1
    sandbox.discard()
    sandbox.discard()  # idempotente

    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM tickets")).scalar() == 0


def test_metrics_and_winners_ignore_failed_patterns():
    fast_but_failed = PatternMetrics("orchestrator")
    fast_but_failed.finish("error", 100)
    ok_slow = PatternMetrics("hierarchical")
    ok_slow.record("node", 10)
    ok_slow.record("node", 20)
    ok_slow.finish("ok", 900)
    ok_fast = PatternMetrics("decentralized")
    ok_fast.record("node", 5)
    ok_fast.record("llm", 8, tokens={"input": 100, "output": 20})
    ok_fast.finish("ok", 400)

    assert ok_fast.first_event_ms == 5 and ok_fast.input_tokens == 100 and ok_fast.output_tokens == 20
    assert winners([fast_but_failed, ok_slow, ok_fast]) == {"fastest": "decentralized", "fewest_steps": "decentralized"}
    assert winners([fast_but_failed]) == {"fastest": None, "fewest_steps": None}


# ------------------------------------------------------------------------------ acceso
def _app(role: str | None) -> FastAPI:
    def require_admin(request: Request):
        if role is None:
            raise HTTPException(status_code=401, detail="Inicia sesión.")
        if role != "ADMIN":
            raise HTTPException(status_code=403, detail="Solo ADMIN.")
        return SimpleNamespace(id=1)

    app = FastAPI()
    app.include_router(create_compare_router(runner=make_runner(), require_admin=require_admin))
    return app


@pytest.mark.parametrize(("role", "status"), [(None, 401), ("CUSTOMER", 403), ("TECHNICIAN", 403)])
def test_only_admin_can_compare(role, status):
    response = TestClient(_app(role)).post("/api/admin/chat/compare/stream", json={"message": "Hola"})
    assert response.status_code == status


def test_admin_receives_an_event_stream_that_ends_with_done():
    with TestClient(_app("ADMIN")).stream("POST", "/api/admin/chat/compare/stream", json={"message": "Hola"}) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())
    assert "event: start" in body and "event: node" in body and "event: done" in body


def test_blank_message_is_rejected():
    response = TestClient(_app("ADMIN")).post("/api/admin/chat/compare/stream", json={"message": "   "})
    assert response.status_code == 422
