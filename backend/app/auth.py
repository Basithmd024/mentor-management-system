from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
import random
import threading

from app.database import get_db
from app.models import User
from app.config import settings
from app.limiter import limiter   # ← IMPORTANT
from app.email_utils import send_otp_email

import sys
from pathlib import Path

# Add the parent directory to sys.path to allow absolute imports
sys.path.append(str(Path(__file__).parent.parent))

import secrets

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter(tags=["Auth"])

# ── In-memory OTP store ──────────────────────────────────────────────
# Structure: { email: { "otp": "123456", "expires": datetime, "verified": False } }
_otp_store: dict = {}
_otp_lock = threading.Lock()

def verify_csrf(request: Request):
    cookie_token = request.cookies.get("csrf_token")
    header_token = request.headers.get("X-CSRF-Token")

    if not cookie_token or not header_token or cookie_token != header_token:
        raise HTTPException(status_code=403, detail="CSRF validation failed")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    
    if token.startswith("Bearer "):
        token = token.split(" ")[1]

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

def get_current_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user

def get_current_mentor(current_user: User = Depends(get_current_user)):
    if current_user.role != "mentor":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Mentor access required")
    return current_user

def get_current_student(current_user: User = Depends(get_current_user)):
    if current_user.role != "student":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Student access required")
    return current_user

def get_current_parent(current_user: User = Depends(get_current_user)):
    if current_user.role != "parent":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parent access required")
    return current_user

class LoginData(BaseModel):
    email: str
    password: str

@router.post("/login")
@limiter.limit("5/minute")
def login(request: Request, data: LoginData, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role}, expires_delta=access_token_expires
    )
    
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        secure=(settings.ENV == "production"),
        samesite="lax",
        max_age=60 * 60 * 24, # 1 day expiration
        path="/"
    )

    csrf_token = secrets.token_urlsafe(16)
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=(settings.ENV == "production"),
        samesite="lax",
        max_age=60 * 60 * 24,
        path="/"
    )
    
    return {
        "message": "Login successful", 
        "user": {
            "id": user.id,
            "role": user.role
        }
    }

@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("csrf_token")
    return {"message": "Logged out successfully"}

@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role
    }


# ── Forgot-password flow ─────────────────────────────────────────────

class ForgotPasswordRequest(BaseModel):
    email: str

class VerifyOtpRequest(BaseModel):
    email: str
    otp: str

class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str


def _generate_otp() -> str:
    return str(random.randint(100000, 999999))


def _cleanup_expired():
    """Remove expired entries from the OTP store."""
    now = datetime.now(timezone.utc)
    expired = [k for k, v in _otp_store.items() if v["expires"] < now]
    for k in expired:
        del _otp_store[k]


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: Request, data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        # Return success anyway so attackers can't enumerate emails
        return {"message": "If an account with that email exists, an OTP has been sent."}

    otp = _generate_otp()
    expires = datetime.now(timezone.utc) + timedelta(minutes=10)

    with _otp_lock:
        _cleanup_expired()
        _otp_store[data.email] = {"otp": otp, "expires": expires, "verified": False}

    send_otp_email(data.email, user.name, otp)

    return {"message": "If an account with that email exists, an OTP has been sent."}


@router.post("/verify-otp")
@limiter.limit("10/minute")
def verify_otp(request: Request, data: VerifyOtpRequest):
    with _otp_lock:
        _cleanup_expired()
        entry = _otp_store.get(data.email)

    if not entry:
        raise HTTPException(status_code=400, detail="No OTP was requested for this email or it has expired.")

    if entry["expires"] < datetime.now(timezone.utc):
        with _otp_lock:
            _otp_store.pop(data.email, None)
        raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")

    if entry["otp"] != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP. Please check and try again.")

    # Mark as verified so reset-password can proceed
    with _otp_lock:
        _otp_store[data.email]["verified"] = True

    return {"message": "OTP verified successfully. You may now reset your password."}


@router.post("/reset-password")
@limiter.limit("5/minute")
def reset_password(request: Request, data: ResetPasswordRequest, db: Session = Depends(get_db)):
    with _otp_lock:
        _cleanup_expired()
        entry = _otp_store.get(data.email)

    if not entry or entry["otp"] != data.otp or not entry.get("verified"):
        raise HTTPException(status_code=400, detail="OTP verification required before resetting password.")

    if len(data.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.password = get_password_hash(data.new_password)
    db.commit()

    # Consume the OTP
    with _otp_lock:
        _otp_store.pop(data.email, None)

    return {"message": "Password has been reset successfully. You can now log in with your new password."}
