import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from app.config import settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password.encode())


def create_access_token(username: str, role: str) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    payload = {
        "sub": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expire_minutes)).timestamp()),
    }
    token = jwt.encode(payload, settings.TRUSTBANK_SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, expire_minutes * 60


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.TRUSTBANK_SECRET_KEY, algorithms=[settings.ALGORITHM])
