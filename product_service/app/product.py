from fastapi import APIRouter, Depends, HTTPException, Query
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, or_
from app.database import get_db
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.models.product import Product, Category
from app.schema import (
    ProductCreate,
    ProductResponse
)
import httpx
import os
import jwt

bearer_scheme = HTTPBearer()


SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
AUTH_URL = "http://127.0.0.1:8002/users"

router = APIRouter(prefix="/products", tags=["Products"])


async def get_current_user(
    credentials = Depends(bearer_scheme)
):
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return payload

    except:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )



async def get_profile(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    async with httpx.AsyncClient(timeout=5.0) as client:
        user_response = await client.get(
            f"{AUTH_URL}/profile",
            params={"email": current_user["sub"]}
        )

        user_response.raise_for_status()
        return user_response.json()




@router.post("/bulk")
def get_products_bulk(
    product_ids: list[int],
    db: Session = Depends(get_db)
):

    products = db.query(Product).filter(
        Product.id.in_(product_ids)
    ).all()

    return [
        {
            "id": product.id,
            "name": product.name,
            "price": str(product.price),
            "stock": product.stock,
            "description": product.description
        }
        for product in products
    ]



@router.post("/create", response_model=ProductResponse)
async def create_product(product: ProductCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    print(f"User {current_user.get('sub')} with role {current_user.get('role')} is creating a product.")

    async with httpx.AsyncClient(timeout=5.0) as client:

        check_role_response = await client.get(
            f"{AUTH_URL}/check-role/",
            params={"role": current_user.get('role')}
        )

        check_role_response.raise_for_status()

    existing = db.query(Product).filter(Product.name == product.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Product already exists")

    new_product = Product(
        category_id=product.category_id,
        name=product.name,
        description=product.description,
        price=product.price,
        stock=product.stock,
        status=product.status,
        image=product.image,
    )

    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


    # Pagination: page, page_size
@router.get("/products")
async def get_products(page: int = Query(1, ge=1),page_size: int = Query(10, ge=1, le=100),db: Session = Depends(get_db)):
    # Calculate offset
        skip = (page - 1) * page_size

        # Get total products
        total = db.query(Product).count()

        # Get paginated products
        products = (
            db.query(Product)
            .offset(skip)
            .limit(page_size)
            .all()
        )

        total_pages = (total + page_size - 1) // page_size

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "data": products
        }


# Pagination: skip, limit
@router.get("/all", response_model=list[ProductResponse])
def get_products(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    products = (
        db.query(Product)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return products


# Searching: search
@router.get("/products/search")
def search_products(
    search: str = Query(..., min_length=1),
    db: Session = Depends(get_db)
):
    products = db.query(Product).filter(
        or_(
            Product.name.ilike(f"%{search}%"),
            Product.description.ilike(f"%{search}%")
        )
    ).all()

    return {
        "total": len(products),
        "data": products
    }


# Sorting: sort_by, order
@router.get("/products/sort")
def sort_products(
    sort_by: str = "price",
    order: str = "asc",
    db: Session = Depends(get_db)
):
    allowed_fields = {
        "id": Product.id,
        "name": Product.name,
        "price": Product.price
    }

    if sort_by not in allowed_fields:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort field"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort order"
        )

    column = allowed_fields[sort_by]

    if order == "asc":
        products = db.query(Product).order_by(
            asc(column), asc(Product.id)
        ).all()
    else:
        products = db.query(Product).order_by(
            desc(column), asc(Product.id)
        ).all()

    return {
        "total": len(products),
        "data": products
    }

# Filtering: category, min_price, max_price
@router.get("/products/filter")
def filter_products(
    category: str | None = None,
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    db: Session = Depends(get_db)
):
    query = db.query(Product)

    if category:
        query = query.filter(
            Product.category == category
        )

    if min_price is not None:
        query = query.filter(
            Product.price >= min_price
        )

    if max_price is not None:
        query = query.filter(
            Product.price <= max_price
        )

    if min_price is not None and max_price is not None:
        if min_price > max_price:
            raise HTTPException(
                status_code=400,
                detail="min_price cannot exceed max_price"
            )

    products = query.all()

    return {
        "total": len(products),
        "data": products
    }


