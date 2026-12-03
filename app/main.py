from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
app = FastAPI(title="Performance Test API", version="0.1.0")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/health/db")
async def health_check(session: AsyncSession = Depends(get_db)):
    query = select(1)
    result = await session.execute(query)
    return {"status": "ok"}