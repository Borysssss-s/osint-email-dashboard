import httpx

from app.core.events import event_bus
from app.schemas.enumeration import SiteRule
from app.services.enumeration import enumerate_email


async def test_enumeracion_publica_eventos_sin_el_correo():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200)

    queue = event_bus.subscribe()
    try:
        await enumerate_email(
            "secreto@ejemplo.com",
            [SiteRule(name="Sitio", url_template="https://found.test/{email}")],
            min_delay=0,
            max_delay=0,
            transport=httpx.MockTransport(handler),
        )
        events = []
        while not queue.empty():
            events.append(queue.get_nowait())
    finally:
        event_bus.unsubscribe(queue)

    assert any(e.kind == "result" and e.data.get("site") == "Sitio" for e in events)
    assert all("secreto@ejemplo.com" not in e.to_sse() for e in events)