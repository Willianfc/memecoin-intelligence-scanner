"""Alert Dispatcher — deduplicação, cooldown e canais externos.

Canais: DB (sempre), WebSocket interno, Telegram/Discord/Webhook (se
credenciais presentes — nunca obrigatórias).
"""

import hashlib
from datetime import timedelta

import httpx
from sqlalchemy import select

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.alert import Alert

log = get_logger("alerts")

# cooldown por tipo+token para evitar spam
DEFAULT_COOLDOWN_MIN = {
    "new_token": 60,
    "opportunity_high": 30,
    "volume_acceleration": 30,
    "smart_money_entry": 30,
    "security_risk": 120,
    "api_failure": 15,
    "default": 30,
}


def _dedup_key(alert_type: str, token_id: int | None, extra: str = "") -> str:
    raw = f"{alert_type}:{token_id}:{extra}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


async def emit_alert(
    alert_type: str,
    title: str,
    message: str,
    *,
    severity: str = "info",
    token_id: int | None = None,
    context: dict | None = None,
    dedup_extra: str = "",
    cooldown_min: int | None = None,
) -> Alert | None:
    """Emite alerta com dedup + cooldown. Retorna o Alert ou None se suprimido."""
    key = _dedup_key(alert_type, token_id, dedup_extra)
    cooldown = cooldown_min or DEFAULT_COOLDOWN_MIN.get(
        alert_type, DEFAULT_COOLDOWN_MIN["default"]
    )

    async with SessionLocal() as session:
        cutoff = utcnow() - timedelta(minutes=cooldown)
        recent = (
            await session.execute(
                select(Alert.id).where(
                    Alert.dedup_key == key, Alert.created_at >= cutoff
                )
            )
        ).scalar_one_or_none()
        if recent:
            return None  # suprimido por cooldown

        alert = Alert(
            alert_type=alert_type,
            severity=severity,
            title=title[:255],
            message=message[:2048],
            token_id=token_id,
            context=context,
            dedup_key=key,
            created_at=utcnow(),
        )
        session.add(alert)
        await session.commit()
        await session.refresh(alert)

    channels = await _deliver_external(alert)
    if channels:
        async with SessionLocal() as session:
            db_alert = await session.get(Alert, alert.id)
            if db_alert:
                db_alert.delivered_channels = channels
                await session.commit()

    # Broadcast WebSocket (import tardio para evitar ciclo)
    try:
        from app.api.ws import broadcast

        await broadcast(
            {
                "type": "alert",
                "data": {
                    "id": alert.id,
                    "alert_type": alert_type,
                    "severity": severity,
                    "title": title,
                    "message": message,
                    "token_id": token_id,
                    "created_at": alert.created_at.isoformat(),
                },
            }
        )
    except Exception:
        pass
    return alert


async def _deliver_external(alert: Alert) -> list[str]:
    """Entrega em canais externos configurados. Falhas não propagam."""
    delivered: list[str] = []
    text = f"[{alert.severity.upper()}] {alert.title}\n{alert.message}"

    if settings.telegram_bot_token and settings.telegram_chat_id:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(
                    f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                    json={
                        "chat_id": settings.telegram_chat_id,
                        "text": text[:4000],
                    },
                )
            delivered.append("telegram")
        except Exception as exc:
            log.warning("telegram_failed", error=str(exc)[:100])

    if settings.discord_webhook_url:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(
                    settings.discord_webhook_url,
                    json={"content": text[:2000]},
                )
            delivered.append("discord")
        except Exception as exc:
            log.warning("discord_failed", error=str(exc)[:100])

    if settings.custom_webhook_url:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(
                    settings.custom_webhook_url,
                    json={
                        "type": alert.alert_type,
                        "severity": alert.severity,
                        "title": alert.title,
                        "message": alert.message,
                        "context": alert.context,
                    },
                )
            delivered.append("webhook")
        except Exception as exc:
            log.warning("webhook_failed", error=str(exc)[:100])

    return delivered
