from fastapi import FastAPI, APIRouter
from app.order import router as order_router

app = FastAPI()
app.include_router(order_router)