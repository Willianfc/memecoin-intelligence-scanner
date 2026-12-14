"""Manutenção do banco — poda de dados e VACUUM periódico.

Regra de retenção: só ficam dados de tokens que passaram no filtro
(score de oportunidade != 'very_low_priority', sinal de estratégia ou
posição paper aberta). Dados de tokens rejeitados ficam apenas
`rejected_retention_hours` para contexto (permite que uma estratégia
detecte um token que "esquenta" sem perder o histórico recente) e
depois são removidos em lotes — mantendo o banco leve.
"""

import asyncio
import sqlite3
from datetime import datetime, timedelta

from sqlalchemy import text

from app.core.clock import ensure_utc, utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.workers.base import get_state, set_state

log = get_logger("maintenance")

# Token "ativo" = passou no filtro OU tem sinal OU posição paper aberta.
# Qualquer outro token é "rejeitado" e seu histórico é podado.
_ACTIVE_TOKENS_SQL = """
    SELECT token_id FROM opportunity_scores
    WHERE classification != 'very_low_priority'
    UNION
    SELECT token_id FROM strategy_signals
    UNION
    SELECT token_id FROM paper_positions WHERE status = 'open'
"""

_BATCH = 5000
_MAX_BATCHES = 300  # teto por ciclo — progresso contínuo entre execuções

# Tabelas pesadas podadas por "token rejeitado + idade"
_REJECTED_TABLES = [
    ("token_snapshots", "collected_at"),
    ("price_history", "ts"),
    ("volume_history", "ts"),
    ("liquidity_history", "ts"),
    ("candles", "ts"),
    ("token_holders", "collected_at"),
    ("ml_features", "feature_ts"),
    ("security_checks", "checked_at"),
]


async def _delete_batches(session, query: str, params: dict) -> int:
    """Deleta em lotes com commit por lote — lock curto por escrita."""
    total = 0
    for _ in range(_MAX_BATCHES):
        result = await session.execute(text(query), params)
        await session.commit()
        deleted = result.rowcount or 0
        total += deleted
        if deleted < _BATCH:
            break
    return total


async def prune_rejected_data() -> dict[str, int]:
    """Remove dados que não passaram no filtro, em lotes."""
    cut_r = utcnow() - timedelta(hours=settings.rejected_retention_hours)
    cut_a = utcnow() - timedelta(days=settings.snapshot_retention_days)
    cut_t = utcnow() - timedelta(days=settings.trade_retention_days)
    cut_api = utcnow() - timedelta(days=settings.api_usage_retention_days)
    cut_log = utcnow() - timedelta(days=settings.system_logs_retention_days)

    stats: dict[str, int] = {}
    async with SessionLocal() as session:
        # Scores rejeitados expiram rápido; scores qualificados envelhecem
        # na retenção normal de snapshots.
        stats["opportunity_scores"] = await _delete_batches(
            session,
            f"""DELETE FROM opportunity_scores WHERE id IN (
                SELECT id FROM opportunity_scores
                WHERE (classification = 'very_low_priority'
                       AND calculated_at < :cut_r)
                   OR calculated_at < :cut_a
                LIMIT {_BATCH})""",
            {"cut_r": cut_r, "cut_a": cut_a},
        )

        # Histórico de tokens rejeitados — janela curta de contexto.
        for table, ts_col in _REJECTED_TABLES:
            stats[table] = await _delete_batches(
                session,
                f"""DELETE FROM {table} WHERE id IN (
                    SELECT id FROM {table}
                    WHERE {ts_col} < :cut_r
                      AND token_id NOT IN ({_ACTIVE_TOKENS_SQL})
                    LIMIT {_BATCH})""",
                {"cut_r": cut_r},
            )

        # Retenções gerais (vale também para tokens qualificados).
        stats["transactions"] = await _delete_batches(
            session,
            f"""DELETE FROM transactions WHERE id IN (
                SELECT id FROM transactions
                WHERE block_timestamp < :cut_t LIMIT {_BATCH})""",
            {"cut_t": cut_t},
        )
        stats["api_usage"] = await _delete_batches(
            session,
            f"""DELETE FROM api_usage WHERE id IN (
                SELECT id FROM api_usage
                WHERE created_at < :cut_api LIMIT {_BATCH})""",
            {"cut_api": cut_api},
        )
        stats["system_logs"] = await _delete_batches(
            session,
            f"""DELETE FROM system_logs WHERE id IN (
                SELECT id FROM system_logs
                WHERE created_at < :cut_log LIMIT {_BATCH})""",
            {"cut_log": cut_log},
        )

    pruned = {k: v for k, v in stats.items() if v}
    log.info("prune_done", deleted=pruned, cutoff_rejected=cut_r.isoformat())
    return stats


def _sync_vacuum() -> None:
    """VACUUM via sqlite3 puro (roda em thread — precisa fora de tx)."""
    db_path = settings.database_url.split("///", 1)[-1]
    con = sqlite3.connect(db_path, timeout=120)
    try:
        con.execute("VACUUM")
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        con.close()


async def vacuum_if_due() -> bool:
    """Roda VACUUM no máximo 1x a cada `vacuum_interval_hours`."""
    last = await get_state("maintenance_last_vacuum")
    now = utcnow()
    if last:
        try:
            # aware-aware: utcnow() tem tz; last gravado com isoformat() tb
            last_dt = ensure_utc(datetime.fromisoformat(last))
            if now - last_dt < timedelta(hours=settings.vacuum_interval_hours):
                return False
        except ValueError:
            pass

    await asyncio.to_thread(_sync_vacuum)
    await set_state("maintenance_last_vacuum", now.isoformat())
    log.info("vacuum_done")
    return True


async def run_maintenance() -> dict:
    """Ciclo do worker: poda + VACUUM quando devido."""
    stats = await prune_rejected_data()
    vacuumed = await vacuum_if_due()
    return {"pruned": stats, "vacuumed": vacuumed}
