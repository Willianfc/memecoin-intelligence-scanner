"""Seed inicial — chains conhecidas (somente endpoints verificados)."""

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.core import Chain

log = get_logger("seed")

# Apenas chains com identificação oficial confirmada.
# Elysium/HyperEVM: NÃO incluir até verificar Chain ID/RPC oficiais.
KNOWN_CHAINS = [
    {
        "chain_id": "solana", "name": "Solana", "chain_type": "solana",
        "native_chain_id": None,
        "explorer_url": "https://solscan.io",
        "gecko_network": "solana", "verified": True,
    },
    {
        "chain_id": "base", "name": "Base", "chain_type": "evm",
        "native_chain_id": 8453,
        "explorer_url": "https://basescan.org",
        "gecko_network": "base", "verified": True,
    },
    {
        "chain_id": "bsc", "name": "BNB Chain", "chain_type": "evm",
        "native_chain_id": 56,
        "explorer_url": "https://bscscan.com",
        "gecko_network": "bsc", "verified": True,
    },
    {
        "chain_id": "eth", "name": "Ethereum", "chain_type": "evm",
        "native_chain_id": 1,
        "explorer_url": "https://etherscan.io",
        "gecko_network": "eth", "verified": True,
    },
    {
        "chain_id": "avax", "name": "Avalanche", "chain_type": "evm",
        "native_chain_id": 43114,
        "explorer_url": "https://snowtrace.io",
        "gecko_network": "avax", "verified": True,
    },
    {
        "chain_id": "arbitrum", "name": "Arbitrum", "chain_type": "evm",
        "native_chain_id": 42161,
        "explorer_url": "https://arbiscan.io",
        "gecko_network": "arbitrum", "verified": True,
    },
    {
        "chain_id": "polygon_pos", "name": "Polygon", "chain_type": "evm",
        "native_chain_id": 137,
        "explorer_url": "https://polygonscan.com",
        "gecko_network": "polygon_pos", "verified": True,
    },
]


async def seed_chains() -> int:
    """Insere chains conhecidas; ativa conforme ENABLED_CHAINS."""
    enabled = set(settings.enabled_chain_list)
    created = 0
    async with SessionLocal() as session:
        for spec in KNOWN_CHAINS:
            existing = (
                await session.execute(
                    select(Chain).where(Chain.chain_id == spec["chain_id"])
                )
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    Chain(
                        **spec,
                        rpc_url=(
                            settings.solana_rpc_url
                            if spec["chain_id"] == "solana"
                            else settings.base_rpc_url
                            if spec["chain_id"] == "base" else None
                        ),
                        enabled=spec["chain_id"] in enabled,
                    )
                )
                created += 1
            else:
                existing.enabled = spec["chain_id"] in enabled
        await session.commit()
    if created:
        log.info("chains_seeded", created=created)
    return created
