from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import User


def find_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def user_exists(db: Session, username: str) -> bool:
    return find_user_by_username(db, username) is not None


def create_user(db: Session, username: str, hashed_password: str, role: str) -> User:
    user = User(username=username, hashed_password=hashed_password, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def find_all_users(db: Session) -> List[User]:
    return db.query(User).order_by(User.id).all()


def update_user_password(db: Session, user: User, hashed_password: str) -> User:
    user.hashed_password = hashed_password
    db.commit()
    db.refresh(user)
    return user


def transfer_balance(db: Session, sender: User, recipient: User, amount: float) -> None:
    sender.balance -= amount
    recipient.balance += amount
    db.commit()
    db.refresh(sender)
    db.refresh(recipient)
