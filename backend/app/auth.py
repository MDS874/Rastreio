from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from .config import settings

# ---------------------------------------------------------------------------
# Hardcoded admin credentials
# To change the password: update ADMIN_PASSWORD below and restart the server.
# ---------------------------------------------------------------------------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin@rastreio123"  # <-- altere esta senha antes de usar em produção!

_ADMIN_PASSWORD_HASH: bytes = bcrypt.hashpw(
    ADMIN_PASSWORD.encode(), bcrypt.gensalt()
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_admin(username: str, password: str) -> bool:
    return username == ADMIN_USERNAME and bcrypt.checkpw(
        password.encode(), _ADMIN_PASSWORD_HASH
    )


def create_access_token(
    subject: str, expires_delta: Optional[timedelta] = None
) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


async def get_current_admin(token: str = Depends(oauth2_scheme)) -> str:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        username: str | None = payload.get("sub")
        if username is None or username != ADMIN_USERNAME:
            raise exc
    except JWTError:
        raise exc
    return username
