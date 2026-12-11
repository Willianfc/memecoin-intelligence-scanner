"""Endpoints de alertas."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.models.alert import Alert
from app.schemas.api import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
async def list_alerts(
    session: AsyncSession = Depends(get_session),
    alert_type: str | None = None,
    severity: str | None = None,
    unacknowledged: bool = False,
    limit: int = Query(100, le=1000),
):
    q = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if alert_type:
        q = q.where(Alert.alert_type == alert_type)
    if severity:
        q = q.where(Alert.severity == severity)
    if unacknowledged:
        q = q.where(Alert.acknowledged.is_(False))
    return (await session.execute(q)).scalars().all()


@router.post("/{alert_id}/acknowledge")
async def acknowledge(
    alert_id: int, session: AsyncSession = Depends(get_session)
):
    alert = await session.get(Alert, alert_id)
    if not alert:
        return {"ok": False}
    alert.acknowledged = True
    await session.commit()
    return {"ok": True}
