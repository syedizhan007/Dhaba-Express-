"""Process-local ordered record of committed status changes for SSE subscribers."""

from collections import defaultdict
from threading import Lock

from app.schemas import StatusEvent

_lock = Lock()
_events: dict[int, list[StatusEvent]] = defaultdict(list)
_subscribers: dict[int, int] = defaultdict(int)


def publish(order_id: int, status: str, minutes: int | None = None) -> None:
    event = StatusEvent(order_id=order_id, status=status, delivery_minutes=minutes)
    with _lock:
        if _subscribers.get(order_id, 0):
            _events[order_id].append(event)


def subscribe(order_id: int) -> int:
    with _lock:
        _subscribers[order_id] += 1
        return len(_events.get(order_id, ()))


def unsubscribe(order_id: int) -> None:
    with _lock:
        _subscribers[order_id] -= 1
        if _subscribers[order_id] == 0:
            del _subscribers[order_id]
            _events.pop(order_id, None)


def since(order_id: int, position: int) -> tuple[list[StatusEvent], int]:
    with _lock:
        events = _events.get(order_id, ())
        return list(events[position:]), len(events)
