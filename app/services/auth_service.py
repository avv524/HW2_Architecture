from datetime import timezone
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.exceptions.errors import BusinessException, ErrorCode
from app.models.entities import User, UserRole
from app.security.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def register(db: Session, username: str, password: str, role: str) -> dict:
    if db.query(User).filter(User.username == username).first():
        raise BusinessException(ErrorCode.VALIDATION_ERROR, "Username already taken")
    user = User(
        username=username,
        password=pwd_context.hash(password),
        role=UserRole(role),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _build_tokens(user)


def login(db: Session, username: str, password: str) -> dict:
    user = db.query(User).filter(User.username == username).first()
    if not user or not pwd_context.verify(password, user.password):
        raise BusinessException(ErrorCode.TOKEN_INVALID, "Invalid credentials")
    return _build_tokens(user)


def refresh(db: Session, refresh_token: str) -> dict:
    from jose import JWTError, ExpiredSignatureError
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise BusinessException(ErrorCode.REFRESH_TOKEN_INVALID, "Not a refresh token")
        user = db.query(User).filter(User.username == payload["sub"]).first()
        if not user:
            raise BusinessException(ErrorCode.REFRESH_TOKEN_INVALID, "User not found")
        return _build_tokens(user)
    except ExpiredSignatureError:
        raise BusinessException(ErrorCode.REFRESH_TOKEN_INVALID, "Refresh token expired")
    except BusinessException:
        raise
    except JWTError:
        raise BusinessException(ErrorCode.REFRESH_TOKEN_INVALID, "Invalid refresh token")


def _build_tokens(user: User) -> dict:
    return {
        "access_token":  create_access_token(user.id, user.username, user.role.value),
        "refresh_token": create_refresh_token(user.id, user.username),
        "token_type":    "Bearer",
        "expires_in":    settings.jwt_access_ttl_minutes * 60,
    }