from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    role: str = Field(default="viewer", max_length=32)
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserRead(UserBase):
    id: str


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None


class Token(BaseModel):
    access_token: str = Field(..., max_length=4096)
    token_type: str = Field(default="bearer", max_length=64)
