import jwt
from fastapi import Depends, Header
from sqlalchemy.orm import Session
from app.database import get_db
from app.security import decode_access_token
from app.exceptions import AppException
from app.crud import find_user_by_username
from app.models import User


def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppException(401, "INVALID_TOKEN", "Thiếu hoặc sai định dạng token xác thực")
    try:
        payload = decode_access_token(authorization.split(" ", 1)[1])
    except jwt.PyJWTError:
        raise AppException(401, "INVALID_TOKEN", "Token không hợp lệ hoặc đã hết hạn")
    user = find_user_by_username(db, payload.get("sub"))
    if not user:
        raise AppException(401, "INVALID_TOKEN", "Token không hợp lệ hoặc đã hết hạn")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise AppException(403, "PERMISSION_DENIED", "Bạn không có quyền truy cập tài nguyên này")
    return current_user
