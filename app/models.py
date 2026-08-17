from sqlalchemy import Column, Integer, String, Float, DateTime, func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="customer", nullable=False)
    balance = Column(Float, default=10000.0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
