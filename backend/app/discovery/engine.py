"""Token Discovery Engine.

Fontes por ciclo:
1. DexScreener /token-profiles/latest/v1 (perfis recentes — NÃO exaustivo)
2. DexScreener /token-boosts/latest/v1 + /top/v1
3. GeckoTerminal /networks/new_pools (pools novas multi-chain)
4. GeckoTerminal trending_pools por chain ativa

Para endereços descobertos via perfis/boosts, resolve os pares completos
via /tokens/v1 (batch) — garante liquidez/preço reais.
"""

import asyncio

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.token import Token
from app.providers.base import CircuitOpen, ProviderError
from app.providers.dexscreener import DexScreenerProvider
from app.providers.geckoterminal import GeckoTerminalProvider
from app.repositories.tokens import (
    normalize_chain,
    select_primary_pair,
    upsert_pair,
    upsert_token,
)

log = get_logger("discovery")


class TokenDiscoveryEngine:
    def __init__(
        self,
        dex: DexScreenerProvider | None = None,
        gt: GeckoTerminalProvider | None = None,
    ) -> None:
        self.dex = dex or DexScreenerProvider()
        self.gt = gt or GeckoTerminalProvider()
        self.stats = {
            "last_cycle_at": None,
            "new_tokens": 0,
            "new_pairs": 0,
            "total_tokens": 0,
        }

    async def run_cycle(self) -> dict:
        """Um ciclo de descoberta. Falhas de provedor isoladas por fonte."""
        enabled = set(settings.enabled_chain_list)
        results = {"new_tokens": 0, "new_pairs": 0, "sources": {}}

        # --- Fonte 1 e 2: profiles + boosts (DexScreener) ---
        try:
            profiles, boosts_latest, boosts_top = await asyncio.gather(
                self.dex.latest_token_profiles(),
                self.dex.latest_boosted_tokens(),
                self.dex.top_boosted_tokens(),
            )
            candidates = self._extract_candidates(
                profiles + boosts_latest + boosts_top, enabled
            )
            found = await self._resolve_candidates(candidates, "dexscreener")
            results["new_tokens"] += found["new_tokens"]
            results["new_pairs"] += found["new_pairs"]
            results["sources"]["dexscreener_profiles"] = len(candidates)
        except (ProviderError, CircuitOpen) as exc:
            log.warning("discovery_source_failed", source="dexscreener", error=str(exc))
            results["sources"]["dexscreener_error"] = str(exc)

        # --- Fonte 3: new_pools multi-chain (GeckoTerminal) ---
        try:
            pools = await self.gt.new_pools()
            found = await self._ingest_gt_pools(pools, enabled, "gt_new_pools")
            results["new_tokens"] += found["new_tokens"]
            results["new_pairs"] += found["new_pairs"]
            results["sources"]["gt_new_pools"] = len(pools)
        except (ProviderError, CircuitOpen) as exc:
            log.warning("discovery_source_failed", source="gt_new_pools", error=str(exc))
            results["sources"]["gt_new_pools_error"] = str(exc)

        # --- Fonte 4: trending por chain ativa ---
        for chain in enabled:
            try:
                pools = await self.gt.trending_pools(chain)
                found = await self._ingest_gt_pools(
                    pools, {chain}, f"gt_trending_{chain}"
                )
                results["new_tokens"] += found["new_tokens"]
                results["new_pairs"] += found["new_pairs"]
                results["sources"][f"gt_trending_{chain}"] = len(pools)
            except (ProviderError, CircuitOpen) as exc:
                results["sources"][f"gt_trending_{chain}_error"] = str(exc)

        self.stats["last_cycle_at"] = utcnow().isoformat()
        self.stats["new_tokens"] += results["new_tokens"]
        self.stats["new_pairs"] += results["new_pairs"]

        if results["new_tokens"]:
            log.info(
                "discovery_cycle",
                new_tokens=results["new_tokens"],
                new_pairs=results["new_pairs"],
            )
        return results

    # ---------------------------------------------------------------

    def _extract_candidates(
        self, items: list[dict], enabled: set[str]
    ) -> dict[str, list[str]]:
        """Extrai endereços por chain de profiles/boosts."""
        candidates: dict[str, list[str]] = {}
        for item in items:
            chain = normalize_chain(item.get("chainId"))
            address = item.get("tokenAddress")
            if not chain or not address or chain not in enabled:
                continue
            candidates.setdefault(chain, [])
            if address not in candidates[chain]:
                candidates[chain].append(address)
        return candidates

    async def _resolve_candidates(
        self, candidates: dict[str, list[str]], source: str
    ) -> dict:
        """Resolve candidatos via /tokens/v1 batch — dados reais de pares."""
        new_tokens = 0
        new_pairs = 0
        async with SessionLocal() as session:
            for chain, addresses in candidates.items():
                try:
                    pairs = await self.dex.tokens_batch(chain, addresses)
                except ProviderError as exc:
                    log.warning("batch_resolve_failed", chain=chain, error=str(exc))
                    continue
                for pair in pairs:
                    created_t, created_p = await self._ingest_normalized_pair(
                        session, pair, source
                    )
                    new_tokens += int(created_t)
                    new_pairs += int(created_p)
            await session.commit()
        return {"new_tokens": new_tokens, "new_pairs": new_pairs}

    async def _ingest_normalized_pair(
        self, session, pair: dict, source: str
    ) -> tuple[bool, bool]:
        """Upsert token + pair a partir de par normalizado DexScreener."""
        chain = normalize_chain(pair.get("chain_id"))
        base = pair.get("base_token") or {}
        address = base.get("address")
        if not chain or not address:
            return False, False

        token, created_t = await upsert_token(
            session,
            chain_id=chain,
            address=address,
            name=base.get("name"),
            symbol=base.get("symbol"),
            image_url=pair.get("image_url"),
            websites=pair.get("websites"),
            socials=pair.get("socials"),
            pair_created_at=pair.get("pair_created_at"),
            discovery_source=source,
        )
        created_p = False
        if pair.get("pair_address"):
            _, created_p = await upsert_pair(
                session,
                token_id=token.id,
                chain_id=chain,
                pair_address=pair["pair_address"],
                dex_id=pair.get("dex_id"),
                base_token_address=address,
                quote_token_address=(pair.get("quote_token") or {}).get("address"),
                base_symbol=base.get("symbol"),
                quote_symbol=(pair.get("quote_token") or {}).get("symbol"),
                liquidity_usd=pair.get("liquidity_usd"),
                pair_created_at=pair.get("pair_created_at"),
                url=pair.get("url"),
            )
            await select_primary_pair(session, token.id)
        return created_t, created_p

    async def _ingest_gt_pools(
        self, pools: list[dict], enabled: set[str], source: str
    ) -> dict:
        """Upsert a partir de pools GeckoTerminal normalizadas."""
        new_tokens = 0
        new_pairs = 0
        async with SessionLocal() as session:
            for pool in pools:
                chain = normalize_chain(pool.get("network"))
                address = pool.get("base_token_address")
                if not chain or not address or chain not in enabled:
                    continue
                # symbol vem no name "SYM / QUOTE"
                symbol = None
                if pool.get("name") and "/" in pool["name"]:
                    symbol = pool["name"].split("/")[0].strip()

                token, created_t = await upsert_token(
                    session,
                    chain_id=chain,
                    address=address,
                    symbol=symbol,
                    pair_created_at=pool.get("pool_created_at"),
                    discovery_source=source,
                )
                created_p = False
                if pool.get("pool_address"):
                    _, created_p = await upsert_pair(
                        session,
                        token_id=token.id,
                        chain_id=chain,
                        pair_address=pool["pool_address"],
                        dex_id=pool.get("dex_id"),
                        base_token_address=address,
                        liquidity_usd=pool.get("liquidity_usd"),
                        pair_created_at=pool.get("pool_created_at"),
                    )
                    await select_primary_pair(session, token.id)
                new_tokens += int(created_t)
                new_pairs += int(created_p)
            await session.commit()
        return {"new_tokens": new_tokens, "new_pairs": new_pairs}

    async def stats_counters(self) -> dict:
        async with SessionLocal() as session:
            total = (
                await session.execute(select(Token).with_only_columns(Token.id))
            ).scalars().all()
            self.stats["total_tokens"] = len(total)
            return self.stats
