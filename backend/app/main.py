"""MIS — Memecoin Intelligence Scanner.

Ponto de entrada FastAPI. Workers asyncio iniciam no lifespan.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import (
    admin, alerts, misc, overview, paper, signals, strategies, tokens, wallets,
)
from app.api.ws import connect, connection_count, disconnect
from app.core.config import settings
from app.core.database import init_db
from app.core.logging import get_logger, setup_logging
from app.services.seed import seed_chains, seed_monitored_wallets
from app.services.strategy_service import seed_strategies

setup_logging()
log = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    log.info("mis_starting", version=__version__, env=settings.env)
    await init_db()
    await seed_chains()
    await seed_monitored_wallets()
    created = await seed_strategies()
    if created:
        log.info("strategies_seeded", created=created)

    from app.paper_trading.engine import ensure_accounts
    from app.core.database import SessionLocal

    async with SessionLocal() as session:
        await ensure_accounts(session)
        await session.commit()

    from app.workers.runner import registry

    registry.start_all()
    log.info("mis_ready")

    yield

    # --- Shutdown ---
    log.info("mis_stopping")
    await registry.stop_all()


app = FastAPI(
    title="Memecoin Intelligence Scanner",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routers v1 ---
app.include_router(overview.router, prefix="/api/v1")
app.include_router(tokens.router, prefix="/api/v1")
app.include_router(signals.router, prefix="/api/v1")
app.include_router(strategies.router, prefix="/api/v1")
app.include_router(paper.router, prefix="/api/v1")
app.include_router(wallets.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(misc.router, prefix="/api/v1")


@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    """Stream de atualizações em tempo real para o dashboard."""
    await connect(websocket)
    try:
        while True:
            # Mantém a conexão viva; dados fluem via broadcast()
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await disconnect(websocket)


@app.get("/")
async def root():
    return {
        "name": "Memecoin Intelligence Scanner",
        "version": __version__,
        "docs": "/docs",
        "ws_clients": connection_count(),
    }
