from pydantic import BaseModel, EmailStr, ConfigDict, Field


class UserCreate(BaseModel):

    name: str
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    role: str = "user"


class UserUpdate(BaseModel):

    name: str | None = None
    email: EmailStr | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):

    id: int
    name: str
    email: EmailStr
    is_active: bool
    role: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)