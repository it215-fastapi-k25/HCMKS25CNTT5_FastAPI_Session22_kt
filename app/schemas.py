from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    role: Optional[str] = "customer"


class UserLoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6)


class TransferRequest(BaseModel):
    to_username: str
    amount: float = Field(..., gt=0)
    note: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    balance: float
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class BalanceResponse(BaseModel):
    username: str
    balance: float
    message: str


class TransferResponse(BaseModel):
    from_username: str
    to_username: str
    amount: float
    from_balance: float
    message: str


class UserListResponse(BaseModel):
    total: int
    users: List[UserResponse]
