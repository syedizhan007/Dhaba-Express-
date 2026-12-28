"""The kitchen: many orders at once, but only STOVES dishes on the fire. (Milestone 6)

Three helpers are READY. You write process_order() and process_all().
Docs: https://docs.python.org/3/library/asyncio-task.html#task-groups
      https://docs.python.org/3/library/asyncio-sync.html#semaphore
"""

import asyncio
import logging
from threading import Lock
from weakref import WeakKeyDictionary

import httpx2
from sqlalchemy import update
from sqlmodel import Session

from app.config import get_settings
from app.database import engine
from app.errors import PaymentFailed
from app.models import Order
from app.services import delivery_minutes, take_payment
from app.status_updates import publish

log = logging.getLogger(__name__)
_stove_lock = Lock()
_stoves_by_loop = WeakKeyDictionary()


def shared_stoves() -> asyncio.Semaphore:
    """One stove pool for every batch on the application's event loop."""
    loop = asyncio.get_running_loop()
    with _stove_lock:
        if loop not in _stoves_by_loop:
            _stoves_by_loop[loop] = asyncio.Semaphore(get_settings().stoves)
        return _stoves_by_loop[loop]


def claim_waiting_orders() -> list[tuple[int, int]]:
    """READY. Move every "placed" order to "paying" in ONE database command.

    Returns [(order_id, total), ...]. Because the database does the check and the
    change together, pressing "cook" twice never pays an order twice.
    """
    with Session(engine) as session:
        rows = session.execute(
            update(Order)
            .where(Order.status == "placed")
            .values(status="paying")
            .returning(Order.id, Order.total)
        ).all()
        session.commit()
    claimed = sorted((row.id, row.total) for row in rows)
    for order_id, _ in claimed:
        publish(order_id, "paying")
    return claimed


def set_status(order_id: int, status: str, minutes: int | None = None) -> None:
    """READY. Save the new status of one order (and the delivery time, if given)."""
    with Session(engine) as session:
        order = session.get(Order, order_id)
        order.status = status
        if minutes is not None:
            order.delivery_minutes = minutes
        session.add(order)
        session.commit()
    log.info("Order %d: %s", order_id, status)
    publish(order_id, status, minutes)


async def cook_dish(order_id: int) -> None:
    """READY. Cooking takes COOK_SECONDS. Call it only while you hold a stove."""
    await asyncio.sleep(get_settings().cook_seconds)


async def process_order(order_id: int, total: int, stoves: asyncio.Semaphore, minutes: int) -> None:
    """paying -> paid -> cooking -> delivered.  Payment failed: failed, and stop (this order only)."""
    try:
        await take_payment(order_id, total)
    except PaymentFailed:
        await asyncio.to_thread(set_status, order_id, "failed")
        return
    await asyncio.to_thread(set_status, order_id, "paid")
    async with stoves:
        await asyncio.to_thread(set_status, order_id, "cooking")
        await cook_dish(order_id)
        await asyncio.to_thread(set_status, order_id, "delivered", minutes)


async def process_all(claimed: list[tuple[int, int]], client: httpx2.AsyncClient) -> None:
    """Runs as a background task: all claimed orders together, in one TaskGroup."""
    minutes = await delivery_minutes(client)
    stoves = shared_stoves()
    async with asyncio.TaskGroup() as group:
        for order_id, total in claimed:
            group.create_task(process_order(order_id, total, stoves, minutes))
    log.info("Finished %d claimed orders", len(claimed))
