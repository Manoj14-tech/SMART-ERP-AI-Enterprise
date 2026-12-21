import os
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models import User

JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-this-secret-before-deploy-0123456789")
JWT_ALGORITHM = "HS256"
passwords = PasswordHash.recommended()
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def hash_password(value: str) -> str:
    return passwords.hash(value)

def verify_password(value: str, hashed: str) -> bool:
    return passwords.verify(value, hashed)

def make_token(user: User):
    expiry = datetime.now(timezone.utc) + timedelta(minutes=int(os.getenv("TOKEN_MINUTES", "45")))
    return jwt.encode({"sub": str(user.id), "role": user.role, "exp": expiry}, JWT_SECRET, algorithm=JWT_ALGORITHM)

def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = db.get(User, int(payload["sub"]))
        if not user or not user.active:
            raise ValueError("inactive")
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

def require_roles(*roles):
    def dependency(user: User = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission for this operation")
        return user
    return dependency
