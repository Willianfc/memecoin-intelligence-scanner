"""Provider GeckoTerminal — https://api.geckoterminal.com/api/v2

Docs: https://api.geckoterminal.com/docs/index.html
Limite conservador: ~30 req/min (configurável via GECKOTERMINAL_RPM).
"""

from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.providers.base import BaseProvider

# Mapeamento chain interno -> network GeckoTerminal (verificado via /networks)
GT_NETWORK_MAP = {
    "solana": "solana",
    "base": "base",
    "bsc": "bsc",
    "eth": "eth",
    "avax": "avax",
    "arbitrum": "arbitrum",
    "polygon_pos": "polygon_pos",
}


def _attr(item: dict, key: str, default=None):
    return (item.get("attributes") or {}).get(key, default)


def _to_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _to_dt(v: Any) -> datetime | None:
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


def normalize_gt_pool(item: dict[str, Any], network: str) -> dict[str, Any]:
    """Normaliza pool GeckoTerminal."""
    rel = item.get("relationships") or {}
    base_rel = ((rel.get("base_token") or {}).get("data") or {})
    dex_rel = ((rel.get("dex") or {}).get("data") or {})
    vol = _attr(item, "volume_usd") or {}
    txns = _attr(item, "transactions") or {}
    pct = _attr(item, "price_change_percentage") or {}

    def tx(key: str) -> tuple[int | None, int | None]:
        w = txns.get(key) or {}
        return w.get("buys"), w.get("sells")

    buys_m5, sells_m5 = tx("m5")
    buys_h1, sells_h1 = tx("h1")
    buys_h6, sells_h6 = tx("h6")
    buys_h24, sells_h24 = tx("h24")

    base_addr = base_rel.get("id", "")
    # ids GT têm formato "{network}_{address}"
    if "_" in base_addr:
        base_addr = base_addr.split("_", 1)[1]
    dex_id = dex_rel.get("id", "")
    if "_" in dex_id:
        dex_id = dex_id.split("_", 1)[1]

    return {
        "network": network,
        "pool_address": _attr(item, "address"),
        "name": _attr(item, "name"),
        "base_token_address": base_addr or None,
        "dex_id": dex_id or None,
        "price_usd": _to_float(_attr(item, "base_token_price_usd")),
        "fdv_usd": _to_float(_attr(item, "fdv_usd")),
        "market_cap_usd": _to_float(_attr(item, "market_cap_usd")),
        "liquidity_usd": _to_float(_attr(item, "reserve_in_usd")),
        "volume_m5": _to_float(vol.get("m5")),
        "volume_h1": _to_float(vol.get("h1")),
        "volume_h6": _to_float(vol.get("h6")),
        "volume_24h": _to_float(vol.get("h24")),
        "buys_m5": buys_m5, "sells_m5": sells_m5,
        "buys_h1": buys_h1, "sells_h1": sells_h1,
        "buys_h6": buys_h6, "sells_h6": sells_h6,
        "buys_24h": buys_h24, "sells_24h": sells_h24,
        "price_change_m5": _to_float(pct.get("m5")),
        "price_change_h1": _to_float(pct.get("h1")),
        "price_change_h6": _to_float(pct.get("h6")),
        "price_change_24h": _to_float(pct.get("h24")),
        "pool_created_at": _to_dt(_attr(item, "pool_created_at")),
    }


class GeckoTerminalProvider(BaseProvider):
    provider_name = "geckoterminal"

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.geckoterminal_base_url,
            rpm=settings.geckoterminal_rpm,
        )

    async def networks(self) -> list[dict[str, Any]]:
        """GET /networks — redes suportadas oficialmente."""
        data = await self.get_json("/networks")
        return data.get("data") or []

    async def new_pools(
        self, network: str | None = None, page: int = 1
    ) -> list[dict[str, Any]]:
        """GET /networks[/net]/new_pools — descoberta de pools novas."""
        if network:
            net = GT_NETWORK_MAP.get(network, network)
            path = f"/networks/{net}/new_pools"
        else:
            path = "/networks/new_pools"
        data = await self.get_json(path, params={"page": page})
        items = data.get("data") or []
        return [
            normalize_gt_pool(i, network or i.get("id", "").split("_")[0])
            for i in items
        ]

    async def trending_pools(
        self, network: str, page: int = 1
    ) -> list[dict[str, Any]]:
        """GET /networks/{net}/trending_pools."""
        net = GT_NETWORK_MAP.get(network, network)
        data = await self.get_json(
            f"/networks/{net}/trending_pools", params={"page": page}
        )
        return [normalize_gt_pool(i, net) for i in (data.get("data") or [])]

    async def pool_detail(
        self, network: str, pool_address: str
    ) -> dict[str, Any] | None:
        """GET /networks/{net}/pools/{pool}."""
        net = GT_NETWORK_MAP.get(network, network)
        data = await self.get_json(f"/networks/{net}/pools/{pool_address}")
        item = data.get("data")
        return normalize_gt_pool(item, net) if item else None

    async def pool_trades(
        self, network: str, pool_address: str
    ) -> list[dict[str, Any]]:
        """GET /networks/{net}/pools/{pool}/trades — swaps recentes c/ USD."""
        net = GT_NETWORK_MAP.get(network, network)
        data = await self.get_json(f"/networks/{net}/pools/{pool_address}/trades")
        out: list[dict[str, Any]] = []
        for i in data.get("data") or []:
            out.append(
                {
                    "tx_hash": _attr(i, "tx_hash"),
                    "side": _attr(i, "kind"),  # buy|sell
                    "maker": _attr(i, "tx_from_address"),
                    "amount_usd": _to_float(_attr(i, "volume_in_usd")),
                    "price_usd": _to_float(
                        _attr(i, "price_to_in_usd")
                        or _attr(i, "price_from_in_usd")
                    ),
                    "block_timestamp": _to_dt(_attr(i, "block_timestamp")),
                    "block_number": _attr(i, "block_number"),
                }
            )
        return [t for t in out if t["tx_hash"]]

    async def pool_ohlcv(
        self,
        network: str,
        pool_address: str,
        timeframe: str = "minute",
        aggregate: int = 1,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """GET /networks/{net}/pools/{pool}/ohlcv/{timeframe}.

        timeframe: day|hour|minute. Retorna lista ordenada por ts asc.
        """
        net = GT_NETWORK_MAP.get(network, network)
        data = await self.get_json(
            f"/networks/{net}/pools/{pool_address}/ohlcv/{timeframe}",
            params={"aggregate": aggregate, "limit": limit, "currency": "usd"},
        )
        ohlcv = ((data.get("data") or {}).get("attributes") or {}).get(
            "ohlcv_list"
        ) or []
        out = []
        for row in ohlcv:
            # formato: [ts, open, high, low, close, volume]
            if not isinstance(row, list) or len(row) < 6:
                continue
            out.append(
                {
                    "ts": datetime.fromtimestamp(row[0], tz=timezone.utc),
                    "open": _to_float(row[1]),
                    "high": _to_float(row[2]),
                    "low": _to_float(row[3]),
                    "close": _to_float(row[4]),
                    "volume_usd": _to_float(row[5]),
                }
            )
        out.sort(key=lambda c: c["ts"])
        return out
