from app.api.users import router as users_router
from app.api.products import router as products_router
from app.api.orders import router as orders_router
from app.api.analytics import router as analytics_router
from fastapi import FastAPI


app = FastAPI(title="Performance Test API", version="0.1.0")
app.include_router(users_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(analytics_router)
