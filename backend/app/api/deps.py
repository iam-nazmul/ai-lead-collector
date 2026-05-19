"""
FastAPI dependency: validates Supabase JWT and returns the user_id.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
import httpx

from app.config import settings
from app.database import get_db

bearer = HTTPBearer()


async def current_user_id(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> str:
    """Validates the Supabase JWT and returns the user UUID."""
    token = creds.credentials
    try:
        # Supabase JWTs are signed with the project JWT secret (same as anon key secret).
        # In production, verify against Supabase JWKS endpoint instead.
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
