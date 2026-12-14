"""Provider Helius — transações parseadas de wallets Solana.

Usa o endpoint Enhanced Transactions:
  GET /v0/addresses/{address}/transactions
Retorna transações já interpretadas (tipo, tokenTransfers,
nativeTransfers, swap events) — evita parser de instruções raw.
Requer HELIUS_API_KEY (free tier: helius.dev).
"""

from typing import Any

from app.core.config import settings
from app.providers.base import BaseProvider


class HeliusProvider(BaseProvider):
    provider_name = "helius"

    def __init__(self) -> None:
        super().__init__(
            base_url="https://api.helius.xyz",
            rpm=100,  # free tier ~10 rps; buckets poupam bursts
        )

    @property
    def enabled(self) -> bool:
        return bool(settings.helius_api_key)

    async def address_transactions(
        self,
        address: str,
        before: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Transações parseadas da wallet, mais recentes primeiro.

        `before` = signature de paginação (retorna txs anteriores a ela).
        """
        params: dict[str, Any] = {
            "api-key": settings.helius_api_key,
            "limit": min(limit, 100),
        }
        if before:
            params["before"] = before
        return await self.get_json(
            f"/v0/addresses/{address}/transactions", params=params
        )
