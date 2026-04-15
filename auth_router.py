# app/routers/auth_router.py
# ─────────────────────────────────────────────────────────────
#  Auth endpoints:
#    POST /auth/register  → create account, returns tokens
#    POST /auth/login     → returns access + refresh token
#    POST /auth/refresh   → swap refresh token for new pair
#    POST /auth/logout    → revoke refresh token
#    GET  /auth/me        → current user info (user_id from token)
# ─────────────────────────────────────────────────────────────

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
 
from database import get_db
from models import User
from auth import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    store_refresh_token, revoke_refresh_token,
    revoke_all_user_tokens, decode_token,
    get_current_user,
)
from schemas import (
    RegisterRequest, LoginRequest, RefreshRequest,
    TokenResponse, AuthResponse, UserOut
)
from config import settings

 
router = APIRouter(prefix="/auth", tags=["Authentication"])

def _build_tokens(user: User, db: Session) -> dict:
    """
    Helper: create access + refresh token pair for a user.
    Stores the refresh token in the DB.
    Returns dict ready for TokenResponse.
    """
    access_token  = create_access_token(user.user_id, user.name)
    refresh_token, expires_at = create_refresh_token(user.user_id)
    store_refresh_token(user.user_id, refresh_token, expires_at, db)
 
    return {
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "token_type":    "bearer",
        "expires_in":    settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }

# ── Register ──────────────────────────────────────────────────
@router.post("/register", response_model=AuthResponse, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """
    Create a new account.
    Phone must be unique — used as login identifier.
    Returns access + refresh tokens immediately (no separate login step).
    """
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email number is already registered"
        )
 
    user = User(
        name          = body.name.strip(),
        phone         = body.email,
        password_hash = hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
 
    tokens = _build_tokens(user, db)
    return AuthResponse(user=UserOut.model_validate(user), tokens=TokenResponse(**tokens))

# ── Login ─────────────────────────────────────────────────────
@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with phone + password.
    Returns a new access token (30 min) and refresh token (7 days).
    """
    user = db.query(User).filter(
        User.email     == body.email,
        User.is_active == True
    ).first()
 
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid phone number or password",
        )
 
    tokens = _build_tokens(user, db)
    return AuthResponse(user=UserOut.model_validate(user), tokens=TokenResponse(**tokens))

# ── Refresh ───────────────────────────────────────────────────
@router.post("/refresh", response_model=TokenResponse)
def refresh_token(body: RefreshRequest, db: Session = Depends(get_db)):
    """
    Exchange a valid refresh token for a new access + refresh token pair.
 
    Token rotation:
      - Old refresh token is revoked in the database
      - New refresh token is stored
      - New access token is returned
 
    If the refresh token is expired, invalid, or already revoked → 401.
    """
    # Decode and validate the refresh token
    payload = decode_token(body.refresh_token, expected_type="refresh")
    user_id: int = payload.get("user_id")
 
    # Check it's in the DB and not revoked
    from models import RefreshToken
    db_token = db.query(RefreshToken).filter(
        RefreshToken.token      == body.refresh_token,
        RefreshToken.user_id    == user_id,
        RefreshToken.is_revoked == False,
    ).first()
 
    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or has been revoked",
        )
 
    # Fetch the user
    user = db.query(User).filter(
        User.user_id   == user_id,
        User.is_active == True
    ).first()
 
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
 
    # Revoke old token → issue new pair (rotation)
    db_token.is_revoked = True
    db.commit()
 
    tokens = _build_tokens(user, db)
    return TokenResponse(**tokens)

# ── Logout ────────────────────────────────────────────────────
@router.post("/logout")
def logout(body: RefreshRequest, db: Session = Depends(get_db)):
    """
    Revoke the provided refresh token.
    The access token will expire naturally (30 min).
    Frontend should delete both tokens from storage.
    """
    revoked = revoke_refresh_token(body.refresh_token, db)
    if not revoked:
        raise HTTPException(status_code=400, detail="Refresh token not found or already revoked")
    return {"message": "Logged out successfully"}

# ── Logout all devices ────────────────────────────────────────
@router.post("/logout-all")
def logout_all(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Revoke ALL refresh tokens for this user (logs out every device).
    user_id is taken from the access token — no body needed.
    """
    revoke_all_user_tokens(current_user.user_id, db)
    return {"message": f"All sessions revoked for user {current_user.user_id}"}

# ── Me (current user) ─────────────────────────────────────────
@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Returns the currently logged-in user's info.
    user_id is extracted from the access token automatically.
    No body or path param needed.
    """
    return current_user