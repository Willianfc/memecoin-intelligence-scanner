"""Repositório de tokens e pares — upserts idempotentes por identidade única.

Identidade do token = (chain_id, address). Nunca por nome/símbolo.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.models.token import Token, TokenPair


def normalize_chain(chain: str | None) -> str | None:
    """Mapeia chainId externo (DexScreener) para chain interna."""
    if not chain:
        return None
    mapping = {
        "ethereum": "eth",
        "avalanche": "avax",
        "polygon": "polygon_pos",
        "solana": "solana",
        "base": "base",
        "bsc": "bsc",
        "arbitrum": "arbitrum",
    }
    c = chain.strip().lower()
    return mapping.get(c, c)


async def get_token(
    session: AsyncSession, chain_id: str, address: str
) -> Token | None:
    result = await session.execute(
        select(Token).where(
            Token.chain_id == chain_id, Token.address == address
        )
    )
    return result.scalar_one_or_none()


async def upsert_token(
    session: AsyncSession,
    *,
    chain_id: str,
    address: str,
    name: str | None = None,
    symbol: str | None = None,
    image_url: str | None = None,
    websites: list | None = None,
    socials: dict | None = None,
    pair_created_at=None,
    discovery_source: str | None = None,
) -> tuple[Token, bool]:
    """Insere ou atualiza token. Retorna (token, created)."""
    token = await get_token(session, chain_id, address)
    now = utcnow()
    if token is None:
        token = Token(
            chain_id=chain_id,
            address=address,
            name=name,
            symbol=symbol,
            image_url=image_url,
            websites=websites,
            socials=socials,
            first_seen_at=now,
            discovered_at=now,
            pair_created_at=pair_created_at,
            discovery_source=discovery_source,
        )
        session.add(token)
        await session.flush()
        return token, True

    # Atualiza apenas campos com novo valor — nunca apaga com None
    if name and not token.name:
        token.name = name
    if symbol and not token.symbol:
        token.symbol = symbol
    if image_url and not token.image_url:
        token.image_url = image_url
    if websites and not token.websites:
        token.websites = websites
    if socials and not token.socials:
        token.socials = socials
    if pair_created_at and (
        token.pair_created_at is None or pair_created_at < token.pair_created_at
    ):
        token.pair_created_at = pair_created_at
    return token, False


async def get_pair(
    session: AsyncSession, chain_id: str, pair_address: str
) -> TokenPair | None:
    result = await session.execute(
        select(TokenPair).where(
            TokenPair.chain_id == chain_id,
            TokenPair.pair_address == pair_address,
        )
    )
    return result.scalar_one_or_none()


async def upsert_pair(
    session: AsyncSession,
    *,
    token_id: int,
    chain_id: str,
    pair_address: str,
    dex_id: str | None = None,
    base_token_address: str | None = None,
    quote_token_address: str | None = None,
    base_symbol: str | None = None,
    quote_symbol: str | None = None,
    liquidity_usd: float | None = None,
    pair_created_at=None,
    url: str | None = None,
) -> tuple[TokenPair, bool]:
    """Insere ou atualiza pool. Retorna (pair, created)."""
    pair = await get_pair(session, chain_id, pair_address)
    if pair is None:
        pair = TokenPair(
            token_id=token_id,
            chain_id=chain_id,
            pair_address=pair_address,
            dex_id=dex_id,
            base_token_address=base_token_address,
            quote_token_address=quote_token_address,
            base_symbol=base_symbol,
            quote_symbol=quote_symbol,
            liquidity_usd=liquidity_usd,
            pair_created_at=pair_created_at,
            url=url,
            first_seen_at=utcnow(),
        )
        session.add(pair)
        await session.flush()
        return pair, True

    pair.dex_id = pair.dex_id or dex_id
    if liquidity_usd is not None:
        pair.liquidity_usd = liquidity_usd
    if url and not pair.url:
        pair.url = url
    return pair, False


async def select_primary_pair(session: AsyncSession, token_id: int) -> None:
    """Elege a pool principal = maior liquidez USD. Idempotente."""
    result = await session.execute(
        select(TokenPair).where(TokenPair.token_id == token_id)
    )
    pairs = result.scalars().all()
    if not pairs:
        return
    best = max(pairs, key=lambda p: p.liquidity_usd or 0.0)
    for p in pairs:
        p.is_primary = p.id == best.id


async def list_active_tokens(
    session: AsyncSession,
    *,
    limit: int = 500,
    min_priority: int = 0,
    chains: list[str] | None = None,
) -> list[Token]:
    """Tokens ativos ordenados por prioridade de coleta."""
    q = (
        select(Token)
        .where(Token.is_active.is_(True), Token.collect_priority >= min_priority)
        .order_by(Token.collect_priority.desc(), Token.discovered_at.desc())
        .limit(limit)
    )
    if chains:
        q = q.where(Token.chain_id.in_(chains))
    result = await session.execute(q)
    return list(result.scalars().all())
