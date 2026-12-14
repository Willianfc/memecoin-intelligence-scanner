"""Seed inicial — chains conhecidas (somente endpoints verificados)."""

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.core import Chain
from app.models.wallet import Wallet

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


# Wallets-alvo do mod (mod.md §4). Endereços de rastreadores públicos —
# identity_confidence reflete que a atribuição não é auditada.
MONITORED_WALLETS = [
    {
        "chain_id": "solana",
        "address": "4vw54BmAogeRV3vPKWyFet5yf8DTLcREzdSzx4rw9Ud9",
        "label": "Decu",
        "source": "kolexplorer",
        "identity_confidence": "unverified",
        "notes": "~US$1.21M/90d, WR 70.9%, hold mediano ~17s (reportado)",
    },
    {
        "chain_id": "solana",
        "address": "CyaE1VxvBrahnPWkqm5VsdCvyS2QmNht2UFrKJHga54o",
        "label": "Cented",
        "source": "kolexplorer",
        "identity_confidence": "unverified",
        "notes": "~US$1.24M/90d, WR 53%, hold mediano ~17s (reportado)",
    },
    {
        "chain_id": "solana",
        "address": "5M8ACGKEXG1ojKDTMH3sMqhTihTgHYMSsZc6W8i7QW3Y",
        "label": "Unipcs / Bonk Guy",
        "source": "subglow",
        "identity_confidence": "rumor",  # atribuição não confirmada
        "notes": "Endereço atribuído por rastreador, sem prova de posse",
    },
    {
        "chain_id": "bsc",
        "address": "0xa81b24db73267eaa56a606f4e7a93ad28a4f7e0c",
        "label": "BSC Wallet 3",
        "source": "dextrading",
        "identity_confidence": "unverified",
        "notes": "EVM — tracking aguarda provider EVM (Bitquery etc)",
    },
    {
        "chain_id": "base",
        "address": "0xcd896b3323ae0f28d2bd5cafa47e1dc92d6f0576",
        "label": "Base Wallet 4",
        "source": "dextrading",
        "identity_confidence": "unverified",
        "notes": "EVM — tracking aguarda provider EVM",
    },
    {
        "chain_id": "eth",
        "address": "0xec54e2a6d83efe7e566cf24a4808d9d4f0d1068c",
        "label": "ETH Wallet 5",
        "source": "dextrading",
        "identity_confidence": "unverified",
        "notes": "EVM — tracking aguarda provider EVM",
    },
]


async def seed_monitored_wallets() -> int:
    """Cadastra as wallets-alvo do mod como monitoradas (idempotente)."""
    created = 0
    async with SessionLocal() as session:
        for spec in MONITORED_WALLETS:
            existing = (
                await session.execute(
                    select(Wallet).where(
                        Wallet.chain_id == spec["chain_id"],
                        Wallet.address == spec["address"],
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    Wallet(**spec, is_monitored=True, first_seen_at=utcnow())
                )
                created += 1
            elif not existing.is_monitored:
                existing.is_monitored = True
                existing.label = spec["label"]
                existing.source = spec["source"]
        await session.commit()
    if created:
        log.info("monitored_wallets_seeded", created=created)
    return created
