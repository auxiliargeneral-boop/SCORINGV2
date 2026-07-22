import os
import bcrypt
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

# Local imports
from .config import db, logger

# Load secrets from environment
JWT_SECRET = os.getenv("JWT_SECRET", "super_secret_antigravity_token_2026_x")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    # Verify user exists in DB
    from .mongo_utils import get_admin_user
    user = get_admin_user(username)
    if not user:
        raise credentials_exception
    return username

# ---------------------------------------------------------------------
# Admin user seeding utilities
# ---------------------------------------------------------------------

def seed_admin_user(db):
    """Create a default admin user if it does not exist.
    Uses ADMIN_USERNAME (default 'admin') and ADMIN_PASSWORD from .env.
    Password is stored hashed with bcrypt.
    """
    admin_username = os.getenv("ADMIN_USERNAME", "admin").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD")
    if not admin_password:
        logger.warning("ADMIN_PASSWORD not set in .env; admin user will not be created.")
        return
    # Check if user already exists
    from .mongo_utils import get_admin_user, create_admin_user
    if get_admin_user(admin_username):
        logger.info("Admin user already exists; skipping seeding.")
        return
    hashed = get_password_hash(admin_password)
    create_admin_user(admin_username, hashed)
    logger.info("Default admin user created.")
