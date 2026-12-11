"""Provider DexScreener — https://api.dexscreener.com

Docs: https://docs.dexscreener.com/api/reference
Todos os métodos retornam dicts normalizados; campos ausentes ficam None.
"""

from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger
from app.providers.base import BaseProvider

log = get_logger("provider.dexscreener")

# Mapeamento chain_id interno -> chainId DexScreener
DEXSCREENER_CHAIN_MAP = {
    "solana": "solana",
    "base": "base",
    "bsc": "bsc",
    "eth": "ethereum",
    "avax": "avalanche",
    "arbitrum": "arbitrum",
    "polygon_pos": "polygon",
}

MAX_BATCH_TOKENS = 30  # limite oficial do endpoint /tokens/v1


def _ts_ms_to_dt(ms: int | None) -> datetime | None:
    if not ms:
        return None
    try:
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    except (OSError, OverflowError, ValueError):
        return None


def normalize_pair(pair: dict[str, Any]) -> dict[str, Any]:
    """Normaliza um par DexScreener para o schema interno."""
    volume = pair.get("volume") or {}
    txns = pair.get("txns") or {}
    liquidity = pair.get("liquidity") or {}
    price_change = pair.get("priceChange") or {}
    base = pair.get("baseToken") or {}
    quote = pair.get("quoteToken") or {}
    info = pair.get("info") or {}

    def tx(key: str) -> tuple[int | None, int | None]:
        w = txns.get(key) or {}
        return w.get("buys"), w.get("sells")

    buys_m5, sells_m5 = tx("m5")
    buys_h1, sells_h1 = tx("h1")
    buys_h6, sells_h6 = tx("h6")
    buys_h24, sells_h24 = tx("h24")

    socials: dict[str, str] = {}
    for s in info.get("socials") or []:
        if isinstance(s, dict) and s.get("type") and s.get("url"):
            socials[s["type"]] = s["url"]

    websites = [
        w.get("url")
        for w in (info.get("websites") or [])
        if isinstance(w, dict) and w.get("url")
    ]

    return {
        "chain_id": pair.get("chainId"),
        "dex_id": pair.get("dexId"),
        "pair_address": pair.get("pairAddress"),
        "url": pair.get("url"),
        "base_token": {
            "address": base.get("address"),
            "name": base.get("name"),
            "symbol": base.get("symbol"),
        },
        "quote_token": {
            "address": quote.get("address"),
            "name": quote.get("name"),
            "symbol": quote.get("symbol"),
        },
        "price_usd": _to_float(pair.get("priceUsd")),
        "price_native": _to_float(pair.get("priceNative")),
        "market_cap": _to_float(pair.get("marketCap")),
        "fdv": _to_float(pair.get("fdv")),
        "liquidity_usd": _to_float(liquidity.get("usd")),
        "liquidity_base": _to_float(liquidity.get("base")),
        "liquidity_quote": _to_float(liquidity.get("quote")),
        "volume_m5": _to_float(volume.get("m5")),
        "volume_h1": _to_float(volume.get("h1")),
        "volume_h6": _to_float(volume.get("h6")),
        "volume_24h": _to_float(volume.get("h24")),
        "buys_m5": buys_m5,
        "sells_m5": sells_m5,
        "buys_h1": buys_h1,
        "sells_h1": sells_h1,
        "buys_h6": buys_h6,
        "sells_h6": sells_h6,
        "buys_24h": buys_h24,
        "sells_24h": sells_h24,
        "price_change_m5": _to_float(price_change.get("m5")),
        "price_change_h1": _to_float(price_change.get("h1")),
        "price_change_h6": _to_float(price_change.get("h6")),
        "price_change_24h": _to_float(price_change.get("h24")),
        "pair_created_at": _ts_ms_to_dt(pair.get("pairCreatedAt")),
        "image_url": info.get("imageUrl"),
        "websites": websites or None,
        "socials": socials or None,
        "boosts": (pair.get("boosts") or {}).get("active"),
    }


def _to_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


class DexScreenerProvider(BaseProvider):
    provider_name = "dexscreener"

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.dexscreener_base_url,
            rpm=settings.dexscreener_rpm,
        )

    async def latest_token_profiles(self) -> list[dict[str, Any]]:
        """GET /token-profiles/latest/v1 — tokens com perfil recente."""
        data = await self.get_json("/token-profiles/latest/v1")
        return data if isinstance(data, list) else []

    async def latest_boosted_tokens(self) -> list[dict[str, Any]]:
        """GET /token-boosts/latest/v1."""
        data = await self.get_json("/token-boosts/latest/v1")
        return data if isinstance(data, list) else []

    async def top_boosted_tokens(self) -> list[dict[str, Any]]:
        """GET /token-boosts/top/v1."""
        data = await self.get_json("/token-boosts/top/v1")
        return data if isinstance(data, list) else []

    async def tokens_batch(
        self, chain_id: str, addresses: list[str]
    ) -> list[dict[str, Any]]:
        """GET /tokens/v1/{chainId}/{addrs} — até 30 endereços por chamada."""
        ds_chain = DEXSCREENER_CHAIN_MAP.get(chain_id, chain_id)
        pairs: list[dict[str, Any]] = []
        for i in range(0, len(addresses), MAX_BATCH_TOKENS):
            chunk = addresses[i : i + MAX_BATCH_TOKENS]
            data = await self.get_json(
                f"/tokens/v1/{ds_chain}/{','.join(chunk)}"
            )
            if isinstance(data, list):
                pairs.extend(normalize_pair(p) for p in data)
        return pairs

    async def token_pairs(
        self, chain_id: str, token_address: str
    ) -> list[dict[str, Any]]:
        """GET /token-pairs/v1/{chainId}/{tokenAddress} — todas as pools."""
        ds_chain = DEXSCREENER_CHAIN_MAP.get(chain_id, chain_id)
        data = await self.get_json(
            f"/token-pairs/v1/{ds_chain}/{token_address}"
        )
        if isinstance(data, list):
            return [normalize_pair(p) for p in data]
        return []

    async def pair_detail(
        self, chain_id: str, pair_address: str
    ) -> dict[str, Any] | None:
        """GET /latest/dex/pairs/{chainId}/{pairId}."""
        ds_chain = DEXSCREENER_CHAIN_MAP.get(chain_id, chain_id)
        data = await self.get_json(f"/latest/dex/pairs/{ds_chain}/{pair_address}")
        pairs = (data or {}).get("pairs") or []
        return normalize_pair(pairs[0]) if pairs else None

    async def search(self, query: str) -> list[dict[str, Any]]:
        """GET /latest/dex/search?q={query}."""
        data = await self.get_json("/latest/dex/search", params={"q": query})
        pairs = (data or {}).get("pairs") or []
        return [normalize_pair(p) for p in pairs]
