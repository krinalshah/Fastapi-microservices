from fastapi import FastAPI, APIRouter
from app.product import router as product_router

app = FastAPI()
app.include_router(product_router)