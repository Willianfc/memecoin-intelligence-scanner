"""Wallet Intelligence — monitoramento dedicado de carteiras-alvo.

Polling Helius Enhanced Transactions → classifica operações da wallet
(buy/sell/transfer/airdrop) → dedup por tx_signature → wallet_transactions
+ posições FIFO via smart_money._update_position.

Não classifica toda transferência como trade: swaps exigem contra-parte
em SOL/wSOL/stable; transferências simples ficam marcadas como
transfer_in/out e não entram no PnL.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.core import CollectorState
from app.models.token import Token
from app.models.wallet import Wallet, WalletTransaction
from app.providers.helius import HeliusProvider
from app.smart_money.service import _update_position, upsert_wallet
from app.workers.base import get_state, set_state

log = get_logger("wallet_intel")

# Mints tratados como lado "quote" (não são o ativo negociado).
WSOL_MINT = "So11111111111111111111111111111111111111112"
QUOTE_MINTS = {
    WSOL_MINT,
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",   # USDT
}

_LAMPORTS_PER_SOL = 1_000_000_000


def _ts(tx: dict[str, Any]) -> datetime:
    return datetime.fromtimestamp(tx["timestamp"], tz=timezone.utc)


def _classify_helius_tx(
    tx: dict[str, Any], wallet_addr: str
) -> list[dict[str, Any]]:
    """Classifica uma Enhanced Transaction da Helius em operações.

    Retorna lista de ops {token_mint, tx_type, side, amount_token}.
    Lista vazia = tx irrelevante/não interpretada.
    """
    ops: list[dict[str, Any]] = []
    sent: dict[str, float] = {}
    received: dict[str, float] = {}
    sol_in = sol_out = 0.0

    for tt in tx.get("tokenTransfers") or []:
        mint = tt.get("mint")
        amt = float(tt.get("tokenAmount") or 0)
        if not mint or amt <= 0:
            continue
        if tt.get("toUserAccount") == wallet_addr:
            received[mint] = received.get(mint, 0) + amt
        if tt.get("fromUserAccount") == wallet_addr:
            sent[mint] = sent.get(mint, 0) + amt

    for nt in tx.get("nativeTransfers") or []:
        sol = float(nt.get("amount") or 0) / _LAMPORTS_PER_SOL
        if nt.get("toUserAccount") == wallet_addr:
            sol_in += sol
        if nt.get("fromUserAccount") == wallet_addr:
            sol_out += sol

    # wSOL recebido conta como saída de quote (venda); enviado = compra
    wsol_in = received.pop(WSOL_MINT, 0.0)
    wsol_out = sent.pop(WSOL_MINT, 0.0)
    sol_in += wsol_in
    sol_out += wsol_out

    # stablecoins tratadas como quote, não como ativo
    for m in list(received):
        if m in QUOTE_MINTS:
            sol_in += received.pop(m)
    for m in list(sent):
        if m in QUOTE_MINTS:
            sol_out += sent.pop(m)

    is_swap = tx.get("type") == "SWAP" or (sol_in > 0 and sent) or (
        sol_out > 0 and received
    )

    for mint, amt in received.items():
        side = "buy" if (sol_out > 0 or is_swap) else "none"
        ops.append({
            "token_mint": mint,
            "tx_type": "swap" if side == "buy" else "transfer_in",
            "side": side,
            "amount_token": amt,
            "sol_leg": sol_out if side == "buy" else None,
        })
    for mint, amt in sent.items():
        side = "sell" if (sol_in > 0 or is_swap) else "none"
        ops.append({
            "token_mint": mint,
            "tx_type": "swap" if side == "sell" else "transfer_out",
            "side": side,
            "amount_token": amt,
            "sol_leg": sol_in if side == "sell" else None,
        })
    if not ops and (sol_in > 0 or sol_out > 0):
        # movimentação só de SOL — depósito/retirada, não trade
        return []
    return ops


async def _upsert_token(session, chain_id: str, mint: str) -> Token:
    token = (
        await session.execute(
            select(Token).where(
                Token.chain_id == chain_id, Token.address == mint
            )
        )
    ).scalar_one_or_none()
    if token is None:
        token = Token(
            chain_id=chain_id,
            address=mint,
            first_seen_at=utcnow(),
            discovered_at=utcnow(),
            discovery_source="wallet_intel",
            is_active=True,
            collect_priority=70,  # wallet monitorada > descoberta aleatória
        )
        session.add(token)
        await session.flush()
    return token


async def _latest_price_usd(session, token_id: int, ts: datetime) -> float | None:
    """Preço mais próximo do evento a partir do histórico já coletado."""
    from app.models.market import PriceHistory

    row = (
        await session.execute(
            select(PriceHistory.price_usd)
            .where(
                PriceHistory.token_id == token_id,
                PriceHistory.ts <= ts,
            )
            .order_by(PriceHistory.ts.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return float(row) if row is not None else None


async def _record_wallet_tx(
    session,
    wallet: Wallet,
    tx: dict[str, Any],
    chain_id: str = "solana",
    token_cache: dict[str, Token] | None = None,
    seen: set[tuple[str, int]] | None = None,
) -> int:
    """Grava ops classificadas com dedup por (wallet, signature, token).

    `seen` = conjunto (signature, token_id) já existente — evita 1 SELECT
    por op quando o caller fez batch lookup. `token_cache` evita SELECT
    de token por mint repetido dentro de uma página.
    """
    sig = tx["signature"]
    ts = _ts(tx)
    ops = _classify_helius_tx(tx, wallet.address)
    if not ops:
        return 0
    recorded = 0
    for op in ops:
        mint = op["token_mint"]
        if token_cache is not None and mint in token_cache:
            token = token_cache[mint]
        else:
            token = await _upsert_token(session, chain_id, mint)
            if token_cache is not None:
                token_cache[mint] = token
        if seen is not None:
            if (sig, token.id) in seen:
                continue
            seen.add((sig, token.id))
        else:
            exists = (
                await session.execute(
                    select(func.count(WalletTransaction.id)).where(
                        WalletTransaction.wallet_id == wallet.id,
                        WalletTransaction.tx_signature == sig,
                        WalletTransaction.token_id == token.id,
                    )
                )
            ).scalar()
            if exists:
                continue
        # Token descoberto depois do trade → sem preço histórico possível;
        # poupa 1 SELECT por op (sync = milhares de tokens novas)
        price = None
        if token.first_seen_at and token.first_seen_at <= ts:
            price = await _latest_price_usd(session, token.id, ts)
        amount_usd = (
            price * op["amount_token"]
            if price is not None and op["amount_token"] else None
        )
        try:
            # SAVEPOINT: race monitor↔sync na uq_wtx_sig vira skip,
            # não mata a página inteira nem a task
            async with session.begin_nested():
                session.add(
                    WalletTransaction(
                        wallet_id=wallet.id,
                        token_id=token.id,
                        side=op["side"],
                        tx_type=op["tx_type"],
                        amount_token=op["amount_token"],
                        amount_sol=op["sol_leg"],
                        amount_usd=amount_usd,
                        price_usd=price,
                        tx_signature=sig,
                        source="helius",
                        block_timestamp=ts,
                    )
                )
                # Posição FIFO — _update_position espera campos de
                # Transaction; SimpleNamespace adapta sem duplicar
                if op["side"] in ("buy", "sell"):
                    pseudo = SimpleNamespace(
                        token_id=token.id,
                        side=op["side"],
                        amount_usd=amount_usd,
                        block_timestamp=ts,
                    )
                    await _update_position(session, wallet.id, pseudo)
        except IntegrityError:
            continue  # monitor real-time já gravou essa op
        wallet.last_activity_at = ts
        recorded += 1
    return recorded


async def monitor_cycle(helius: HeliusProvider) -> dict:
    """Polling das wallets monitoradas — pega txs recentes e grava novas."""
    if not helius.enabled:
        return {"skipped": "HELIUS_API_KEY não configurada"}
    stats = {"wallets": 0, "recorded": 0, "failed": 0}
    async with SessionLocal() as session:
        wallets = (
            await session.execute(
                select(Wallet).where(
                    Wallet.is_monitored.is_(True),
                    Wallet.chain_id == "solana",  # Helius = Solana
                )
            )
        ).scalars().all()

    for w in wallets:
        try:
            # Pagina até a última signature conhecida — wallets hiperativas
            # podem passar de 20 txs entre polls; limit=20 perderia o meio.
            state_key = f"wallet_last_sig_{w.id}"
            last_known = await get_state(state_key)
            batch: list[dict] = []
            before = None
            newest = None
            for _ in range(5):  # teto 500 txs/ciclo/wallet
                txs = await helius.address_transactions(
                    w.address, before=before, limit=100
                )
                if not txs:
                    break
                if newest is None:
                    newest = txs[0]["signature"]
                new = [t for t in txs if t["signature"] != last_known]
                batch.extend(new)
                if len(new) < len(txs) or len(txs) < 100:
                    break  # chegou em território conhecido ou fim do histórico
                before = txs[-1]["signature"]
            async with SessionLocal() as session:
                recorded = 0
                for tx in reversed(batch):  # cronológico p/ posição FIFO
                    recorded += await _record_wallet_tx(
                        session, w, tx, chain_id=w.chain_id
                    )
                await session.commit()
            if newest:
                await set_state(state_key, newest)
            stats["wallets"] += 1
            stats["recorded"] += recorded
        except Exception as exc:
            stats["failed"] += 1
            log.warning(
                "wallet_monitor_failed", wallet=w.address, error=str(exc)[:200]
            )
    if stats["recorded"]:
        log.info("wallet_monitor_cycle", **stats)
    return stats


async def sync_wallet_history(
    helius: HeliusProvider, wallet_id: int, days: int = 30
) -> dict:
    """Backfill paginado da wallet. Checkpoint em collector_state."""
    if not helius.enabled:
        return {"skipped": "HELIUS_API_KEY não configurada"}
    cutoff = utcnow() - timedelta(days=days)
    key = f"wallet_sync_{wallet_id}"
    before = await get_state(key)
    await set_state(f"wallet_sync_days_{wallet_id}", str(days))
    stats = {"found": 0, "recorded": 0, "pages": 0, "done": False}

    async with SessionLocal() as session:
        wallet = await session.get(Wallet, wallet_id)
        if wallet is None:
            return {"error": "wallet não encontrada"}
        addr, chain_id = wallet.address, wallet.chain_id

    while stats["pages"] < 300:  # teto: ~30k txs por chamada
        txs = await helius.address_transactions(addr, before=before, limit=100)
        if not txs:
            break
        stats["pages"] += 1
        stats["found"] += len(txs)
        async with SessionLocal() as session:
            w = await session.get(Wallet, wallet_id)
            # Dedup em lote: 1 SELECT por página em vez de ~100
            sigs = [t["signature"] for t in txs]
            existing = (
                await session.execute(
                    select(
                        WalletTransaction.tx_signature,
                        WalletTransaction.token_id,
                    ).where(
                        WalletTransaction.wallet_id == wallet_id,
                        WalletTransaction.tx_signature.in_(sigs),
                    )
                )
            ).all()
            seen = {(s, tid) for s, tid in existing}
            token_cache: dict[str, Token] = {}
            for tx in reversed(txs):
                if _ts(tx) < cutoff:
                    stats["done"] = True
                    break
                stats["recorded"] += await _record_wallet_tx(
                    session, w, tx, chain_id=chain_id,
                    token_cache=token_cache, seen=seen,
                )
            try:
                await session.commit()
            except Exception as exc:
                # checkpoint NÃO avança — página retomável no próximo run
                await session.rollback()
                log.warning(
                    "wallet_sync_page_failed",
                    wallet_id=wallet_id,
                    error=str(exc)[:200],
                )
                break
        before = txs[-1]["signature"]
        await set_state(key, before)
        if len(txs) < 100 or stats["done"]:
            stats["done"] = True
            break
        await asyncio.sleep(0.2)  # pacing ~5 req/s — longe do teto free
    if stats["done"]:
        await set_state(key, "")
        await set_state(f"wallet_sync_days_{wallet_id}", "")
    log.info("wallet_sync", wallet_id=wallet_id, **stats)
    return stats


async def resume_pending_syncs(helius: HeliusProvider) -> dict:
    """Retoma syncs históricos interrompidos (restart/erro), SEQUENCIAL.

    Escaneia collector_state por checkpoints `wallet_sync_<id>` não vazios
    e continua cada um de onde parou — 1 wallet por vez pra não saturar
    o rate limit do Helius (rodar 2 em paralelo dobrava os 429s).
    """
    if not helius.enabled:
        return {"skipped": "HELIUS_API_KEY não configurada"}
    async with SessionLocal() as session:
        rows = (
            await session.execute(
                select(CollectorState).where(
                    CollectorState.key.like("wallet_sync_%"),
                    ~CollectorState.key.like("wallet_sync_days_%"),
                    CollectorState.value != "",
                )
            )
        ).scalars().all()
    resumed = {}
    for row in rows:
        wallet_id = int(row.key.split("_")[-1])
        days = int(await get_state(f"wallet_sync_days_{wallet_id}") or 90)
        log.info("wallet_sync_resume", wallet_id=wallet_id, days=days)
        resumed[wallet_id] = await sync_wallet_history(
            helius, wallet_id, days=days
        )
    return resumed
