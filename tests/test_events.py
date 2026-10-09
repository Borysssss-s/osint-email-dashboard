import json

from app.core.events import Event, EventBus


def test_to_sse_tiene_formato_correcto():
    line = Event(kind="log", message="hola", data={"n": 1}).to_sse()

    assert line.startswith("data: ")
    assert line.endswith("\n\n")
    payload = json.loads(line[len("data: "):])
    assert payload["kind"] == "log"
    assert payload["data"] == {"n": 1}


async def test_publica_a_todos_los_suscriptores():
    bus = EventBus()
    q1 = bus.subscribe()
    q2 = bus.subscribe()

    bus.publish(Event(kind="log", message="x"))

    assert (await q1.get()).message == "x"
    assert (await q2.get()).message == "x"


def test_unsubscribe_deja_de_recibir_eventos():
    bus = EventBus()
    queue = bus.subscribe()
    bus.unsubscribe(queue)

    bus.publish(Event(kind="log", message="x"))

    assert queue.empty()
    assert bus.subscriber_count == 0


def test_cliente_lento_no_bloquea_la_publicacion():
    bus = EventBus(queue_size=2)
    queue = bus.subscribe()

    for i in range(10):
        bus.publish(Event(kind="log", message=str(i)))  # no debe lanzar excepciones

    assert queue.qsize() == 2