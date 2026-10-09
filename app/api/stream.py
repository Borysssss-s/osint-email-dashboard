import asyncio
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.core.events import Event, event_bus

router = APIRouter(prefix="/api/v1", tags=["stream"])

HEARTBEAT_SECONDS = 15.0


async def _event_stream(request: Request) -> AsyncIterator[str]:
    queue = event_bus.subscribe()
    try:
        yield Event(kind="system", message="conectado al stream").to_sse()
        while True:
            if await request.is_disconnected():
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=HEARTBEAT_SECONDS)
            except TimeoutError:
                # Comentario SSE: el navegador lo ignora, pero mantiene la conexión viva.
                yield ": heartbeat\n\n"
                continue
            yield event.to_sse()
    finally:
        event_bus.unsubscribe(queue)


@router.get("/stream")
async def stream(request: Request) -> StreamingResponse:
    return StreamingResponse(
        _event_stream(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )