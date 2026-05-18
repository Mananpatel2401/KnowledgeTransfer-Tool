"""Authentication dependencies for FastAPI route protection.

Provides dependency injection functions for extracting and validating
JWT tokens from request headers, enforcing role-based access control.

Usage:
    from app.auth.dependencies import get_current_user, require_admin

    @router.get("/protected")
    async def protected_route(user=Depends(get_current_user)):
        ...

    @router.get("/admin-only")
    async def admin_route(user=Depends(require_admin)):
        ...
"""

import logging

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.service import decode_access_token, get_user_by_id
from app.database import get_db

logger = logging.getLogger("app.auth.dependencies")

# HTTP Bearer scheme for Swagger UI integration
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db=Depends(get_db),
) -> dict:
    """Extract and validate the current user from JWT token.

    Args:
        credentials: Bearer token from Authorization header.
        db: Database connection.

    Returns:
        User dict with id, username, email, role, is_active, sids.

    Raises:
        HTTPException: 401 if token is missing, invalid, or expired.
        HTTPException: 403 if user account is deactivated.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    return user


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Ensure the current user has admin role.

    Args:
        user: Current authenticated user.

    Returns:
        User dict if admin.

    Raises:
        HTTPException: 403 if user is not an admin.
    """
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user
