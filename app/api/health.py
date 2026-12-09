from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health():
    return {"status": "ok"}


@router.get("/db")
async def health_database(session: AsyncSession = Depends(get_db)):
    try:
        await session.execute(text("SELECT 1"))

        return {"status": "ok", "database": "available"}

    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable")
