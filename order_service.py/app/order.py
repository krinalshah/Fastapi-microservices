
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from decimal import Decimal
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.database import get_db
from app.models.order_model import Order, OrderItem,OutboxEvent

from app.schema import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
    OrderItemCreate,
    OrderItemResponse,
    OrderProductResponse
)

import os 

bearer_scheme = HTTPBearer()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

AUTH_URL = "http://127.0.0.1:8002/users"
PRODUCT_SERVICE_URL = "http://127.0.0.1:8002/products"


router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)


import httpx
from fastapi import HTTPException

PRODUCT_SERVICE_URL = "http://localhost:8001"

def get_current_user(
    credentials = Depends(bearer_scheme)
):
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return payload

    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )



async def get_profile(db: Session = Depends(get_db), current_user=Depends(get_current_user),product_list: list[int] = Query(...)):
    async with httpx.AsyncClient(timeout=5.0) as client:
        user_response = await client.get(
            f"{AUTH_URL}/profile",
            params={"email": current_user["sub"]}
        )

        user_response.raise_for_status()
        return user_response.json()

async def get_products_bulk(product_ids: list[int]):

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:

            response = await client.post(
                f"{PRODUCT_SERVICE_URL}/products/bulk",
                json={"product_ids": product_ids}
            )

            response.raise_for_status()

            return response.json()

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Product Service unavailable"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Failed to fetch products"
        )



# 1. CREATE ORDER
@router.post( "/",response_model=OrderResponse,status_code=status.HTTP_201_CREATED)
async def create_order (order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_profile)
    ):

    try:
        total_amount = Decimal("0.00")
        order_items = []

        # Step 1: Collect all product IDs
        product_ids = [
            item.product_id
            for item in order_data.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise HTTPException(
                status_code=400,
                detail="Duplicate product IDs are not allowed"
            )

        # Step 2: Call Product Service ONCE
        products = await get_products_bulk(product_ids)

        # Step 3: Convert product list into dictionary
        product_map = {
            product["id"]: product
            for product in products
        }

        # Step 4: Validate and calculate prices
        for item in order_data.items:

            product = product_map.get(item.product_id)

            if not product:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found"
                )

            if item.quantity <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Quantity must be greater than zero"
                )

            if product["stock"] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product['name']}"
                )

            item_price = Decimal(product["price"])

            subtotal = item_price * item.quantity

            total_amount += subtotal

            order_items.append(
                OrderItem(
                    product_id=product["id"],
                    quantity=item.quantity,
                    price=item_price
                )
            )

        # Step 5: Create order
        new_order = Order(
            user_id=current_user.id,
            total_amount=total_amount,
            shipping_address=order_data.shipping_address,
            order_status="pending",
            items=order_items
        )

        db.add(new_order)
        db.flush()

        # Step 6: Create outbox event
        event = OutboxEvent(
            event_type="order_created",
            payload={
                "order_id": new_order.id,
                "user_id": new_order.user_id,
                "total_amount": str(total_amount),
                "status": "pending"
            }
        )

        db.add(event)

        # Step 7: Commit
        db.commit()
        db.refresh(new_order)

        return new_order

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create order"
        )


# 2. GET ALL ORDERS (ADMIN)
@router.get("/", response_model=list[OrderResponse])
def get_all_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    orders = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.product)
    ).order_by(Order.created_at.desc()).all()

    return orders


# 3. GET LOGGED-IN USER ORDERS
@router.get("/my-orders", response_model=list[OrderResponse])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    orders = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.product)
    ).filter(
        Order.user_id == current_user.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return orders


# 4. GET ORDER BY ID
@router.get("/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.product)
    ).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# 5. UPDATE ORDER STATUS (ADMIN)
@router.patch("/{order_id}/status")
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    allowed_statuses = [
        "pending",
        "confirmed",
        "processing",
        "shipped",
        "delivered",
        "cancelled"
    ]

    if status_data.order_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status"
        )

    order.order_status = status_data.order_status

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order": order
    }


# 6. DELETE ORDER (ADMIN)
@router.delete("/{order_id}")
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    db.delete(order)
    db.commit()

    return {
        "message": "Order deleted successfully"
    }




