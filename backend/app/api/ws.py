"""WebSocket manager — broadcast de atualizações ao dashboard."""

import asyncio
import json

from fastapi import WebSocket

from app.core.logging import get_logger

log = get_logger("ws")

_connections: set[WebSocket] = set()
_lock = asyncio.Lock()


async def connect(ws: WebSocket) -> None:
    await ws.accept()
    async with _lock:
        _connections.add(ws)
    log.info("ws_client_connected", total=len(_connections))


async def disconnect(ws: WebSocket) -> None:
    async with _lock:
        _connections.discard(ws)


async def broadcast(message: dict) -> None:
    """Envia JSON para todos os clientes conectados."""
    if not _connections:
        return
    payload = json.dumps(message, default=str)
    dead: list[WebSocket] = []
    async with _lock:
        targets = list(_connections)
    for ws in targets:
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    if dead:
        async with _lock:
            for ws in dead:
                _connections.discard(ws)


def connection_count() -> int:
    return len(_connections)
