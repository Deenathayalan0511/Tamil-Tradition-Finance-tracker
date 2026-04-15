import hashlib
import datetime
from typing import Tuple
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from main import get_db
from models import User,RefreshToken
from config import settings

def hash_password(password: str) -> str:
    """SHA-256 hash of the password."""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    return hash_password(plain) == hashed

def _make_token(payload: dict, expire_delta: datetime.timedelta) -> str:
    """Base function to create a signed JWT token."""
    data = payload.copy()
    data["exp"] = datetime.datetime.utcnow() + expire_delta
    return jwt.encode(data, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(user_id: int, name: str) -> str:
     return _make_token(
        {"user_id": user_id, "name": name, "type": "access"},
        datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

def create_refresh_token(user_id: int) -> Tuple[str, datetime.datetime]:
    expires_at = datetime.datetime.utcnow() + datetime.timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    token = _make_token(
        {"user_id": user_id, "type": "refresh"},
        datetime.timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    return token, expires_at

 
def store_refresh_token(user_id: int, token: str,
                        expires_at: datetime.datetime, db: Session) -> None:
    """Save a new refresh token to the database."""
    db_token = RefreshToken(
        user_id    = user_id,
        token      = token,
        is_revoked = False,
        expires_at = expires_at,
    )
    db.add(db_token)
    db.commit()

def revoke_all_user_tokens(user_id: int, db: Session) -> None:
    """Revoke ALL active refresh tokens for a user (used on password change / full logout)."""
    db.query(RefreshToken).filter(
        RefreshToken.user_id    == user_id,
        RefreshToken.is_revoked == False
    ).update({"is_revoked": True})
    db.commit()

def decode_token(token: str, expected_type: str) -> dict:
    """
    Decode and validate a JWT token.
    Raises HTTP 401 on any error.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
 
    if payload.get("type") != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Expected {expected_type} token",
        )
    return payload

security = HTTPBearer()
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
     
     payload = decode_token(credentials.credentials, expected_type="access")
     user_id: int = payload.get("user_id")
     if not user_id:
        raise HTTPException(status_code=401, detail="Token missing user_id")
 
     user = db.query(User).filter(
        User.user_id  == user_id,
        User.is_active == True
    ).first()
 
     if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated",
        )
     return user







