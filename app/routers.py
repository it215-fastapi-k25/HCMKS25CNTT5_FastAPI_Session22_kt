from fastapi import APIRouter, Depends, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user, require_admin
from app.exceptions import AppException
from app.models import User
from app.schemas import (
    BalanceResponse,
    ChangePasswordRequest,
    TokenResponse,
    TransferRequest,
    TransferResponse,
    UserListResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.security import create_access_token, hash_password, verify_password
from app import crud

router = APIRouter()


@router.post("/api/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    if crud.user_exists(db, payload.username):
        raise AppException(409, "USER_ALREADY_EXISTS", f"Tên đăng nhập '{payload.username}' đã tồn tại")
    role = payload.role if payload.role in ("customer", "admin") else "customer"
    try:
        return crud.create_user(db, payload.username, hash_password(payload.password), role)
    except SQLAlchemyError:
        db.rollback()
        raise AppException(500, "INTERNAL_SERVER_ERROR", "Không thể tạo tài khoản, vui lòng thử lại sau")


@router.post("/api/auth/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    user = crud.find_user_by_username(db, payload.username)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise AppException(401, "INVALID_CREDENTIALS", "Sai tên đăng nhập hoặc mật khẩu")
    token, expires_in = create_access_token(user.username, user.role)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.post("/api/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, current_user.hashed_password):
        raise AppException(401, "INVALID_CREDENTIALS", "Mật khẩu cũ không chính xác")
    if payload.old_password == payload.new_password:
        raise AppException(400, "SAME_PASSWORD", "Mật khẩu mới không được trùng mật khẩu cũ")
    try:
        crud.update_user_password(db, current_user, hash_password(payload.new_password))
    except SQLAlchemyError:
        db.rollback()
        raise AppException(500, "INTERNAL_SERVER_ERROR", "Không thể đổi mật khẩu, vui lòng thử lại sau")
    return {"message": "Đổi mật khẩu thành công"}


@router.get("/api/account/balance", response_model=BalanceResponse)
def get_balance(current_user: User = Depends(get_current_user)):
    return BalanceResponse(
        username=current_user.username,
        balance=current_user.balance,
        message=f"Chào mừng {current_user.username} quay trở lại TrustBank Digital",
    )


@router.post("/api/account/transfer", response_model=TransferResponse)
def transfer(
    payload: TransferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.to_username == current_user.username:
        raise AppException(400, "INVALID_TRANSFER", "Không thể tự chuyển tiền cho chính mình")
    recipient = crud.find_user_by_username(db, payload.to_username)
    if not recipient:
        raise AppException(404, "RECIPIENT_NOT_FOUND", f"Không tìm thấy người nhận '{payload.to_username}'")
    if current_user.balance < payload.amount:
        raise AppException(400, "INSUFFICIENT_BALANCE", "Số dư không đủ để thực hiện giao dịch")
    try:
        crud.transfer_balance(db, current_user, recipient, payload.amount)
    except SQLAlchemyError:
        db.rollback()
        raise AppException(500, "INTERNAL_SERVER_ERROR", "Không thể thực hiện giao dịch, vui lòng thử lại sau")
    return TransferResponse(
        from_username=current_user.username,
        to_username=recipient.username,
        amount=payload.amount,
        from_balance=current_user.balance,
        message="Chuyển tiền thành công",
    )


@router.get("/api/admin/users", response_model=UserListResponse)
def list_users(admin_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = crud.find_all_users(db)
    return UserListResponse(total=len(users), users=users)
