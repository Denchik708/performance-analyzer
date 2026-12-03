from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import UserNotFoundError, UserAlreadyExistsError
from app.schemas.user import UserResponse, UserCreate
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["Users"])

async def get_user_service(session: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(session)

@router.post("/", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate, service: UserService = Depends(get_user_service)):
    try:
        new_user = await service.create_user(user)
    except UserAlreadyExistsError:
        raise HTTPException(status_code=409, detail="User already exists!")
    return new_user

@router.get("/{user_id}", response_model=UserResponse, status_code=200)
async def get_user_by_id(user_id: int, service: UserService = Depends(get_user_service)):
    try:
        user = await service.get_user_by_id(user_id)
    except UserNotFoundError:
        raise HTTPException(status_code=404, detail='User is not found')
    return user

@router.get("/", response_model=list[UserResponse], status_code=200)
async def get_users(limit: int = Query(default=100, ge=1, le=1000),
                    offset: int =  Query(default=0, ge=0),
                    service: UserService = Depends(get_user_service)):
    users = await service.get_users(limit, offset)
    return users
