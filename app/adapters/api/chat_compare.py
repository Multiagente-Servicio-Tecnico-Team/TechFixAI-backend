"""POST /api/admin/chat/compare/stream: compara las tres arquitecturas en vivo (SSE, solo ADMIN).

No toca el contrato de POST /api/chat. Cada evento sale como `event: <tipo>` y
`data: <json>`; si el navegador se desconecta, las tres ejecuciones se cancelan.
"""
import asyncio
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.adapters.patterns.compare import ComparisonBusy, CompareRunner


class CompareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Escribe un mensaje.")
        return value


def sse(event: dict[str, Any]) -> str:
    data = json.dumps(event, ensure_ascii=False, default=str)
    return f"event: {event['type']}\ndata: {data}\n\n"


def create_compare_router(*, runner: CompareRunner, require_admin: Callable[[Request], Any]) -> APIRouter:
    router = APIRouter(tags=["admin chat"])

    @router.post("/api/admin/chat/compare/stream")
    async def compare(body: CompareIn, request: Request, admin: Any = Depends(require_admin)):
        try:
            run = runner.start(message=body.message, customer_id=admin.id, owner=admin.id)
        except ComparisonBusy:
            return JSONResponse(status_code=429, content={
                "detail": "Ya tienes una comparación en curso. Espera a que termine.", "code": "comparison_busy",
            })

        async def stream() -> AsyncIterator[str]:
            try:
                yield ": inicio\n\n"
                while True:
                    if await request.is_disconnected():
                        break
                    events = await asyncio.to_thread(run.next_events, 0.4)
                    if events is None:
                        break
                    for event in events:
                        yield sse(event)
            finally:
                run.cancel()

        return StreamingResponse(stream(), media_type="text/event-stream", headers={
            "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
        })

    return router
