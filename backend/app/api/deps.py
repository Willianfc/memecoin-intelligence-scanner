"""Dependências compartilhadas da API."""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session


async def require_admin(x_admin_token: str = Header(default="")) -> None:
    """Protege endpoints administrativos."""
    if not x_admin_token or x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="token administrativo inválido")


SessionDep = Depends(get_session)
AdminDep = Depends(require_admin)
