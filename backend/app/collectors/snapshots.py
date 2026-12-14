"""Snapshot Collector — coleta periódica de dados de mercado.

Para cada token ativo, busca dados reais via DexScreener /tokens/v1 (batch
de 30) e grava TokenSnapshot imutável + atualiza cache desnormalizado.

Prioridade dinâmica:
- posição aberta em paper trading -> sempre coleta
- tokens novos (<6h) -> alta
- aceleração de volume -> alta
- inativos -> reduzida
- reprovados em segurança -> mínima
"""

from datetime import timedelta

from sqlalchemy import func, select

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.market import TokenSnapshot
from app.models.paper import PaperPosition
from app.models.token import Token, TokenPair
from app.providers.base import ProviderError
from app.providers.dexscreener import DexScreenerProvider, normalize_pair

log = get_logger("collector.snapshots")

BATCH_SIZE = 30
MAX_TOKENS_PER_CYCLE = 300


def compute_collect_priority(
    token: Token,
    *,
    has_open_position: bool = False,
    volume_accel: float | None = None,
) -> int:
    """Prioridade 0-100 de coleta por token."""
    prio = 50
    now = utcnow()

    if has_open_position:
        prio += 40
    if token.pair_created_at and (now - token.pair_created_at) < timedelta(hours=6):
        prio += 30
    if volume_accel is not None and volume_accel >= 2.0:
        prio += 20
    if token.last_snapshot_at and (now - token.last_snapshot_at) > timedelta(hours=24):
        prio -= 30
    if token.security_status == "rejected":
        prio -= 50

    return max(0, min(100, prio))


class SnapshotCollector:
    def __init__(self, dex: DexScreenerProvider | None = None) -> None:
        self.dex = dex or DexScreenerProvider()
        self.stats = {"last_cycle_at": None, "snapshots_written": 0, "errors": 0}

    async def run_cycle(self) -> dict:
        async with SessionLocal() as session:
            tokens = await self._pick_tokens(session)

        if not tokens:
            return {"snapshots": 0, "tokens": 0}

        # Agrupa por chain para batch
        by_chain: dict[str, list[Token]] = {}
        for t in tokens:
            by_chain.setdefault(t.chain_id, []).append(t)

        written = 0
        for chain, chain_tokens in by_chain.items():
            addresses = [t.address for t in chain_tokens]
            try:
                pairs = await self.dex.tokens_batch(chain, addresses)
            except ProviderError as exc:
                self.stats["errors"] += 1
                log.warning("snapshot_batch_failed", chain=chain, error=str(exc))
                continue
            written += await self._persist(chain_tokens, pairs)

        self.stats["last_cycle_at"] = utcnow().isoformat()
        self.stats["snapshots_written"] += written
        return {"snapshots": written, "tokens": len(tokens)}

    async def _pick_tokens(self, session) -> list[Token]:
        """Seleciona tokens por prioridade; tokens com posição aberta primeiro."""
        open_token_ids = set(
            (
                await session.execute(
                    select(PaperPosition.token_id).where(
                        PaperPosition.status == "open"
                    )
                )
            ).scalars().all()
        )
        result = await session.execute(
            select(Token)
            .where(Token.is_active.is_(True))
            .order_by(Token.collect_priority.desc(), Token.discovered_at.desc())
            .limit(MAX_TOKENS_PER_CYCLE)
        )
        tokens = list(result.scalars().all())

        # Recalcula prioridades e persiste
        for t in tokens:
            t.collect_priority = compute_collect_priority(
                t, has_open_position=t.id in open_token_ids
            )
        await session.commit()

        tokens.sort(
            key=lambda t: (t.id in open_token_ids, t.collect_priority),
            reverse=True,
        )
        return tokens

    async def _persist(self, tokens: list[Token], pairs: list[dict]) -> int:
        """Grava snapshots imutáveis — nunca sobrescreve histórico."""
        by_addr = {t.address: t for t in tokens}
        # Agrupa pares por token; usa a pool de maior liquidez como snapshot
        best_by_token: dict[str, dict] = {}
        for pair in pairs:
            base = pair.get("base_token") or {}
            addr = base.get("address")
            if not addr or addr not in by_addr:
                continue
            current = best_by_token.get(addr)
            liq = pair.get("liquidity_usd") or 0.0
            if current is None or liq > (current.get("liquidity_usd") or 0.0):
                best_by_token[addr] = pair

        written = 0
        async with SessionLocal() as session:
            now = utcnow()
            for addr, token in by_addr.items():
                pair = best_by_token.get(addr)
                if pair is None:
                    continue

                # pair_id da pool primária se existir
                pair_id = None
                res = await session.execute(
                    select(TokenPair.id).where(
                        TokenPair.chain_id == token.chain_id,
                        TokenPair.pair_address == pair.get("pair_address"),
                    )
                )
                pair_id = res.scalar_one_or_none()

                session.add(
                    TokenSnapshot(
                        token_id=token.id,
                        pair_id=pair_id,
                        price_usd=pair.get("price_usd"),
                        market_cap=pair.get("market_cap"),
                        fdv=pair.get("fdv"),
                        liquidity_usd=pair.get("liquidity_usd"),
                        volume_m5=pair.get("volume_m5"),
                        volume_h1=pair.get("volume_h1"),
                        volume_h6=pair.get("volume_h6"),
                        volume_24h=pair.get("volume_24h"),
                        buys_m5=pair.get("buys_m5"),
                        sells_m5=pair.get("sells_m5"),
                        buys_h1=pair.get("buys_h1"),
                        sells_h1=pair.get("sells_h1"),
                        buys_h6=pair.get("buys_h6"),
                        sells_h6=pair.get("sells_h6"),
                        buys_24h=pair.get("buys_24h"),
                        sells_24h=pair.get("sells_24h"),
                        price_change_m5=pair.get("price_change_m5"),
                        price_change_h1=pair.get("price_change_h1"),
                        price_change_h6=pair.get("price_change_h6"),
                        price_change_24h=pair.get("price_change_24h"),
                        source="dexscreener",
                        collected_at=now,
                    )
                )
                written += 1

                # Cache desnormalizado
                db_token = await session.get(Token, token.id)
                if db_token:
                    db_token.last_price_usd = pair.get("price_usd")
                    db_token.last_market_cap = pair.get("market_cap")
                    db_token.last_liquidity_usd = pair.get("liquidity_usd")
                    db_token.last_volume_24h = pair.get("volume_24h")
                    db_token.last_snapshot_at = now
                    if pair.get("pair_created_at") and not db_token.pair_created_at:
                        db_token.pair_created_at = pair["pair_created_at"]
                    if pair.get("image_url") and not db_token.image_url:
                        db_token.image_url = pair["image_url"]

            await session.commit()
        return written


class TradeCollector:
    """Coleta trades reais (GeckoTerminal) para tokens prioritários.

    Fornece buy_volume_usd/sell_volume_usd exatos e compradores únicos —
    necessário para FFL/PC exatos e Smart Money.
    """

    MAX_PAIRS_PER_CYCLE = 20

    def __init__(self, gt=None) -> None:
        from app.providers.geckoterminal import GeckoTerminalProvider

        self.gt = gt or GeckoTerminalProvider()
        self.stats = {"last_cycle_at": None, "trades_written": 0, "errors": 0}

    async def run_cycle(self) -> dict:
        from app.models.market import Transaction

        async with SessionLocal() as session:
            pairs = (
                (
                    await session.execute(
                        select(TokenPair)
                        .join(Token, Token.id == TokenPair.token_id)
                        .where(Token.is_active.is_(True))
                        .order_by(Token.collect_priority.desc())
                        .limit(self.MAX_PAIRS_PER_CYCLE)
                    )
                )
                .scalars()
                .all()
            )

        written = 0
        for pair in pairs:
            try:
                trades = await self.gt.pool_trades(pair.chain_id, pair.pair_address)
            except ProviderError as exc:
                self.stats["errors"] += 1
                log.warning("trades_fetch_failed", pair=pair.pair_address, error=str(exc))
                continue

            async with SessionLocal() as session:
                seen_tx: set[str] = set()
                for t in trades:
                    if not t.get("block_timestamp"):
                        continue
                    # dedup intra-batch: autoflush=False torna o SELECT
                    # cego a inserts pendentes — GT pode repetir tx_hash
                    tx_hash = t["tx_hash"]
                    if tx_hash in seen_tx:
                        continue
                    seen_tx.add(tx_hash)
                    # dedup por (pair_id, tx_hash, log_index=0)
                    exists = (
                        await session.execute(
                            select(Transaction.id).where(
                                Transaction.pair_id == pair.id,
                                Transaction.tx_hash == t["tx_hash"],
                                Transaction.log_index == 0,
                            )
                        )
                    ).scalar_one_or_none()
                    if exists:
                        continue
                    session.add(
                        Transaction(
                            token_id=pair.token_id,
                            pair_id=pair.id,
                            tx_hash=t["tx_hash"],
                            log_index=0,
                            side=t.get("side") or "buy",
                            maker_address=t.get("maker"),
                            amount_usd=t.get("amount_usd"),
                            price_usd=t.get("price_usd"),
                            block_timestamp=t["block_timestamp"],
                            source="geckoterminal",
                        )
                    )
                    written += 1
                await session.commit()

        self.stats["last_cycle_at"] = utcnow().isoformat()
        self.stats["trades_written"] += written
        return {"trades": written}


class CandleCollector:
    """Coleta candles OHLCV reais para tokens prioritários."""

    MAX_PAIRS_PER_CYCLE = 10

    def __init__(self, gt=None) -> None:
        from app.providers.geckoterminal import GeckoTerminalProvider

        self.gt = gt or GeckoTerminalProvider()

    async def run_cycle(self) -> dict:
        from app.models.market import Candle

        async with SessionLocal() as session:
            pairs = (
                (
                    await session.execute(
                        select(TokenPair)
                        .join(Token, Token.id == TokenPair.token_id)
                        .where(Token.is_active.is_(True))
                        .order_by(Token.collect_priority.desc())
                        .limit(self.MAX_PAIRS_PER_CYCLE)
                    )
                )
                .scalars()
                .all()
            )

        written = 0
        for pair in pairs:
            try:
                candles = await self.gt.pool_ohlcv(
                    pair.chain_id, pair.pair_address, "minute", 1, 100
                )
            except ProviderError:
                continue
            async with SessionLocal() as session:
                existing = set(
                    (
                        await session.execute(
                            select(Candle.ts).where(
                                Candle.pair_id == pair.id,
                                Candle.timeframe == "minute",
                            )
                        )
                    ).scalars().all()
                )
                for c in candles:
                    if c["ts"] in existing:
                        continue
                    session.add(
                        Candle(
                            token_id=pair.token_id,
                            pair_id=pair.id,
                            timeframe="minute",
                            open=c["open"],
                            high=c["high"],
                            low=c["low"],
                            close=c["close"],
                            volume_usd=c["volume_usd"],
                            ts=c["ts"],
                        )
                    )
                    written += 1
                await session.commit()
        return {"candles": written}
