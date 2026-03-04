from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, ExpiredSignatureError
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions.errors import BusinessException, ErrorCode
from app.models.entities import User, UserRole
from app.security.jwt_handler import decode_token

bearer_scheme = HTTPBearer()


def _get_token_payload(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise BusinessException(ErrorCode.TOKEN_INVALID, "Not an access token")
        return payload
    except ExpiredSignatureError:
        raise BusinessException(ErrorCode.TOKEN_EXPIRED, "Access token expired")
    except JWTError:
        raise BusinessException(ErrorCode.TOKEN_INVALID, "Invalid token")


class CurrentUser:
    """Dependency — возвращает словарь {user_id, username, role}."""
    def __call__(self, payload: dict = Depends(_get_token_payload)) -> dict:
        return {
            "user_id": payload["user_id"],
            "username": payload["sub"],
            "role": payload["role"],
        }


def require_roles(*roles: str):
    """Dependency factory — проверяет роль из JWT."""
    def dependency(current_user: dict = Depends(CurrentUser())) -> dict:
        if current_user["role"] not in roles:
            raise BusinessException(ErrorCode.ACCESS_DENIED,
                                    f"Required role: {roles}, got: {current_user['role']}")
        return current_user
    return dependency


get_current_user = CurrentUser()