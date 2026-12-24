from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse
)

# Import your authentication dependency
from app.product import get_profile


router = APIRouter(
    prefix="/cart",
    tags=["Cart"]
)


# Helper: Get or create user's cart
def get_or_create_cart(db: Session, user_id):

    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


# 1. ADD PRODUCT TO CART
@router.post("/add", status_code=status.HTTP_200_OK)
def add_to_cart(
    request: CartItemCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_profile)
):

    if request.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero"
        )

    # Check product exists
    product = db.query(Product).filter(
        Product.id == request.product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # Get or create cart
    cart = get_or_create_cart(db, current_user.id)

    # Check if product already exists in cart
    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.product_id == request.product_id
    ).first()

    if cart_item:
        cart_item.quantity += request.quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            product_id=request.product_id,
            quantity=request.quantity
        )
        db.add(cart_item)

    db.commit()

    return {
        "message": "Product added to cart successfully"
    }


# 2. GET USER CART
@router.get("/", response_model=CartResponse)
def get_cart(
    db: Session = Depends(get_db),
    current_user=Depends(get_profile)
):

    cart = db.query(Cart).options(
        joinedload(Cart.items)
    ).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart is empty"
        )

    return cart


# 3. UPDATE CART ITEM QUANTITY
@router.put("/update/{item_id}")
def update_cart_item(
    item_id: int,
    request: CartItemUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    if request.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero"
        )

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    cart_item.quantity = request.quantity

    db.commit()

    return {
        "message": "Cart quantity updated successfully"
    }


# 4. REMOVE PRODUCT FROM CART
@router.delete("/remove/{item_id}")
def remove_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    db.delete(cart_item)
    db.commit()

    return {
        "message": "Product removed from cart successfully"
    }


# 5. CLEAR ENTIRE CART
@router.delete("/clear")
def clear_cart(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).delete(synchronize_session=False)

    db.commit()

    return {
        "message": "Cart cleared successfully"
    }