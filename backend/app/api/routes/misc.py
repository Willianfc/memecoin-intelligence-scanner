"""Endpoints diversos — backtest, ML status, segurança, saúde."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.database import get_session
from app.models.backtest import BacktestRun
from app.models.ml import MLModel
from app.models.security import SecurityCheck
from app.models.token import Token

router = APIRouter(tags=["misc"])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/backtests")
async def list_backtests(session: AsyncSession = Depends(get_session)):
    rows = (
        await session.execute(
            select(BacktestRun).order_by(BacktestRun.created_at.desc()).limit(50)
        )
    ).scalars().all()
    return [
        {
            "id": r.id, "strategy_id": r.strategy_id,
            "status": r.status, "status_message": r.status_message,
            "period_start": r.period_start, "period_end": r.period_end,
            "created_at": r.created_at, "finished_at": r.finished_at,
        }
        for r in rows
    ]


@router.get("/backtests/{run_id}/result")
async def backtest_result(run_id: int, session: AsyncSession = Depends(get_session)):
    from app.models.backtest import BacktestResult

    r = (
        await session.execute(
            select(BacktestResult)
            .where(BacktestResult.run_id == run_id)
            .order_by(BacktestResult.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if r is None:
        return {"error": "resultado não encontrado"}
    return r


@router.post("/backtests/{strategy_id}")
async def trigger_backtest(
    strategy_id: int,
    _admin: None = Depends(__import__("app.api.deps", fromlist=["require_admin"]).require_admin),
):
    """Dispara backtest de uma estratégia sobre snapshots reais (admin)."""
    from app.backtesting.engine import run_backtest

    return await run_backtest(strategy_id)


@router.get("/ml/status")
async def ml_status(session: AsyncSession = Depends(get_session)):
    """Status honesto do ML — sem modelos até dados suficientes."""
    from app.models.market import TokenSnapshot
    from app.models.ml import MLFeature, MLPrediction

    snapshots = (await session.execute(select(func.count(TokenSnapshot.id)))).scalar() or 0
    features = (await session.execute(select(func.count(MLFeature.id)))).scalar() or 0
    predictions = (await session.execute(select(func.count(MLPrediction.id)))).scalar() or 0
    models = (await session.execute(select(MLModel))).scalars().all()

    return {
        "enabled": False,
        "reason": "Machine Learning desativado — dados insuficientes para treino confiável",
        "snapshots_collected": snapshots,
        "feature_rows": features,
        "predictions": predictions,
        "models": [
            {"name": m.name, "version": m.version, "target": m.target,
             "is_active": m.is_active, "trained_on_samples": m.trained_on_samples}
            for m in models
        ],
        "minimum_samples_required": 10_000,
    }


@router.get("/security/{token_id}")
async def token_security(token_id: int, session: AsyncSession = Depends(get_session)):
    rows = (
        await session.execute(
            select(SecurityCheck)
            .where(SecurityCheck.token_id == token_id)
            .order_by(SecurityCheck.checked_at.desc())
            .limit(5)
        )
    ).scalars().all()
    return rows


@router.get("/security")
async def security_overview(session: AsyncSession = Depends(get_session)):
    """Distribuição de status de segurança nos tokens."""
    rows = (
        await session.execute(
            select(Token.security_status, func.count(Token.id))
            .group_by(Token.security_status)
        )
    ).all()
    return {status or "pending": cnt for status, cnt in rows}
