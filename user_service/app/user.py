import jwt
import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from app.models.user import User
from app.schema import UserCreate, UserUpdate, UserResponse, SignInRequest, TokenResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from fastapi.encoders import jsonable_encoder
from typing import Annotated
from app.database import get_db
from fastapi import Depends, FastAPI
from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["Users"])

load_dotenv()

bearer_scheme = HTTPBearer()


SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(data: UserCreate, db: Session = Depends(get_db)):
    email = str(data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    user = User(
        name=data.name.strip(),
        email=email,
        hashed_password=password_hash.hash(data.password),
        role = data.role
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user



def create_access_token(user: User):
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=30
    )

    payload = {
        "sub": user.email,
        "role": user.role.name,
        "exp": expires_at,
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

@router.post("/signin", response_model=TokenResponse)
def signin(data: SignInRequest, db: Session = Depends(get_db)):
    email = str(data.email).lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not password_hash.verify(data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    access_token = create_access_token(user)

    return {"access_token": access_token, "token_type": "bearer"}



def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        email = payload.get("sub")
        if not isinstance(email, str):
            raise InvalidTokenError("Invalid subject")

    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    return user


@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user

@router.get("/check-role")
def require_roles(*allowed_roles: str):
    def role_checker(
        current_user=Depends(get_current_user)
    ):

        user_role = current_user.role.name
       
        if user_role not in allowed_roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this resource"
            )

        return current_user

    return role_checker



@router.get("/profile")
def get_profile(email:str, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user
   