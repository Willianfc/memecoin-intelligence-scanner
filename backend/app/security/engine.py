"""Token Security Engine (seção 10).

Fontes gratuitas sem chave:
- GoPlus Security API (EVM: base, bsc, eth, avax, arbitrum, polygon)
  https://api.gopluslabs.io/api/v1/token_security/{chain_id}?contract_addresses=
- RugCheck (Solana) https://api.rugcheck.xyz/v1/tokens/{mint}/report/summary

Regras:
- Verificação indisponível -> status insufficient_data, nunca inventa.
- Sem resultado -> dados nulos, não zero.
- Níveis: approved | attention | high_risk | rejected | insufficient_data.
"""

import httpx

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.security import SecurityCheck
from app.models.token import Token

log = get_logger("security")

GOPLUS_CHAIN_IDS = {
    "base": "8453",
    "bsc": "56",
    "eth": "1",
    "avax": "43114",
    "arbitrum": "42161",
    "polygon_pos": "137",
}

STATUS_APPROVED = "approved"
STATUS_ATTENTION = "attention"
STATUS_HIGH_RISK = "high_risk"
STATUS_REJECTED = "rejected"
STATUS_INSUFFICIENT = "insufficient_data"


def _b(v) -> bool | None:
    """'1'/'0'/'true'/'false' -> bool; ausente -> None."""
    if v is None:
        return None
    return str(v).strip().lower() in ("1", "true", "yes")


class TokenSecurityEngine:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=15.0)

    async def close(self) -> None:
        await self._client.aclose()

    # ---------------- GoPlus (EVM) ----------------
    async def check_evm(self, token: Token) -> SecurityCheck | None:
        chain_num = GOPLUS_CHAIN_IDS.get(token.chain_id)
        if not chain_num or not settings.goplus_enabled:
            return None
        try:
            resp = await self._client.get(
                f"https://api.gopluslabs.io/api/v1/token_security/{chain_num}",
                params={"contract_addresses": token.address},
            )
            resp.raise_for_status()
            result = (resp.json().get("result") or {}).get(token.address.lower())
            if result is None:
                # tenta com o endereço original
                result = (resp.json().get("result") or {}).get(token.address)
            if not result:
                return SecurityCheck(
                    token_id=token.id, status=STATUS_INSUFFICIENT,
                    providers_used=["goplus"], checked_at=utcnow(),
                )
        except Exception as exc:
            log.warning("goplus_failed", token=token.address, error=str(exc)[:200])
            return SecurityCheck(
                token_id=token.id, status=STATUS_INSUFFICIENT,
                flags=[f"goplus_error:{str(exc)[:100]}"],
                providers_used=["goplus"], checked_at=utcnow(),
            )

        flags: list[str] = []
        is_honeypot = _b(result.get("is_honeypot"))
        can_sell = None if is_honeypot else True
        buy_tax = _pct(result.get("buy_tax"))
        sell_tax = _pct(result.get("sell_tax"))
        tax_modifiable = _b(result.get("transfer_pausable")) or _b(
            result.get("is_blacklisted")
        )
        is_proxy = _b(result.get("is_proxy"))
        has_mint = _b(result.get("is_mintable"))
        has_blacklist = _b(result.get("is_blacklisted"))
        has_whitelist = _b(result.get("is_whitelisted"))
        lp_locked = None
        lp_holders = result.get("lp_holders") or []
        if lp_holders:
            locked_pct = sum(
                _pct(h.get("percent")) or 0
                for h in lp_holders
                if h.get("is_locked") == 1
            )
            lp_locked = locked_pct > 50

        top10 = None
        holders = result.get("holders") or []
        if holders:
            top10 = sum((_pct(h.get("percent")) or 0) for h in holders[:10]) * 100

        # Avaliação
        score = 100.0
        if is_honeypot:
            score -= 100
            flags.append("honeypot detectado")
        if sell_tax and sell_tax > 10:
            score -= 30
            flags.append(f"taxa de venda {sell_tax:.1f}%")
        if buy_tax and buy_tax > 10:
            score -= 15
            flags.append(f"taxa de compra {buy_tax:.1f}%")
        if has_mint:
            score -= 25
            flags.append("contrato mintable")
        if is_proxy:
            score -= 15
            flags.append("proxy atualizável")
        if has_blacklist:
            score -= 15
            flags.append("função blacklist presente")
        if _b(result.get("can_take_back_ownership")):
            score -= 20
            flags.append("owner pode retomar posse")
        if _b(result.get("hidden_owner")):
            score -= 20
            flags.append("owner oculto")
        if _b(result.get("selfdestruct")):
            score -= 40
            flags.append("selfdestruct presente")
        if _b(result.get("external_call")):
            score -= 5
        if lp_locked is False:
            score -= 25
            flags.append("liquidez não bloqueada")
        if top10 and top10 > 80:
            score -= 15
            flags.append(f"top10 concentra {top10:.0f}%")

        status = _score_to_status(score)
        return SecurityCheck(
            token_id=token.id,
            status=status,
            score=max(0.0, score),
            is_honeypot=is_honeypot,
            can_sell=can_sell,
            has_mint_authority=has_mint,
            has_blacklist=has_blacklist,
            is_proxy_upgradable=is_proxy,
            buy_tax_pct=buy_tax,
            sell_tax_pct=sell_tax,
            tax_modifiable=tax_modifiable,
            lp_locked=lp_locked,
            top10_holders_pct=top10,
            flags=flags or None,
            providers_used=["goplus"],
            checked_at=utcnow(),
        )

    # ---------------- RugCheck (Solana) ----------------
    async def check_solana(self, token: Token) -> SecurityCheck | None:
        if not settings.rugcheck_enabled:
            return None
        try:
            resp = await self._client.get(
                f"https://api.rugcheck.xyz/v1/tokens/{token.address}/report/summary"
            )
            if resp.status_code == 404:
                return SecurityCheck(
                    token_id=token.id, status=STATUS_INSUFFICIENT,
                    providers_used=["rugcheck"], checked_at=utcnow(),
                )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            log.warning("rugcheck_failed", token=token.address, error=str(exc)[:200])
            return SecurityCheck(
                token_id=token.id, status=STATUS_INSUFFICIENT,
                flags=[f"rugcheck_error:{str(exc)[:100]}"],
                providers_used=["rugcheck"], checked_at=utcnow(),
            )

        score_rugcheck = data.get("score")  # menor = melhor no rugcheck
        risks = data.get("risks") or []
        flags = [r.get("name", "risco") for r in risks[:10]]
        # Normaliza: rugcheck score 0-~100k; score interno = 100 - min(risk,100)
        internal = max(0.0, 100.0 - min((score_rugcheck or 0) / 100, 100.0))

        mint_authority = None
        freeze_authority = None
        token_meta = data.get("tokenMeta") or {}
        if "mintAuthority" in data:
            mint_authority = data["mintAuthority"] is not None
        if "freezeAuthority" in data:
            freeze_authority = data["freezeAuthority"] is not None

        top10 = None
        top_holders = data.get("topHolders") or []
        if top_holders:
            top10 = sum(h.get("pct", 0) or 0 for h in top_holders[:10])

        status = _score_to_status(internal)
        return SecurityCheck(
            token_id=token.id,
            status=status,
            score=internal,
            has_mint_authority=mint_authority,
            has_freeze_authority=freeze_authority,
            top10_holders_pct=top10,
            flags=flags or None,
            providers_used=["rugcheck"],
            checked_at=utcnow(),
        )

    async def check_token(self, token: Token) -> SecurityCheck:
        """Dispatcher por tipo de chain."""
        if token.chain_id == "solana":
            check = await self.check_solana(token)
        else:
            check = await self.check_evm(token)

        if check is None:
            check = SecurityCheck(
                token_id=token.id,
                status=STATUS_INSUFFICIENT,
                flags=[f"sem provedor de segurança para chain '{token.chain_id}'"],
                providers_used=[],
                checked_at=utcnow(),
            )
        return check


def _pct(v) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _score_to_status(score: float) -> str:
    if score <= 20:
        return STATUS_REJECTED
    if score <= 45:
        return STATUS_HIGH_RISK
    if score <= 75:
        return STATUS_ATTENTION
    return STATUS_APPROVED


async def run_security_cycle(engine: TokenSecurityEngine) -> dict:
    """Verifica tokens pendentes/sem verificação recente."""
    from sqlalchemy import select

    checked = 0
    async with SessionLocal() as session:
        # Tokens sem security check ainda (prioridade: novos)
        subq = select(SecurityCheck.token_id)
        tokens = (
            (
                await session.execute(
                    select(Token)
                    .where(Token.is_active.is_(True), ~Token.id.in_(subq))
                    .order_by(Token.discovered_at.desc())
                    .limit(25)
                )
            )
            .scalars().all()
        )
        for token in tokens:
            check = await engine.check_token(token)
            session.add(check)
            token.security_status = check.status
            if check.status == STATUS_REJECTED:
                token.collect_priority = max(0, token.collect_priority - 50)
            checked += 1
        await session.commit()
    return {"checked": checked}
