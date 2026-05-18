"""Authentication API routes.

Provides endpoints for user registration, login, profile retrieval,
user management (admin), and SID assignment (SRS §2).

Routes:
    POST /api/v1/auth/register — Register a new user
    POST /api/v1/auth/login — Authenticate and receive JWT
    GET  /api/v1/auth/me — Get current user profile
    GET  /api/v1/auth/users — List all users (admin only)
    PUT  /api/v1/auth/users/{user_id}/sids — Update user SIDs (admin only)
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_current_user, require_admin
from app.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    SIDAssignRequest,
    TokenResponse,
    UserResponse,
)
from app.auth.service import (
    authenticate_user,
    create_access_token,
    create_user,
    get_all_users,
    get_user_by_id,
    update_user_sids,
)
from app.database import get_db

logger = logging.getLogger("app.auth.router")

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, db=Depends(get_db)):
    """Register a new user account.

    Creates a user with the 'user' role and returns a JWT token.

    Args:
        request: Registration data (username, email, password).
        db: Database connection.

    Returns:
        TokenResponse with JWT access token.

    Raises:
        HTTPException: 409 if username already exists.
    """
    try:
        user = await create_user(
            db,
            username=request.username,
            password=request.password,
            email=request.email,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

    token = create_access_token(user["id"], user["role"])

    logger.info("User registered", extra={"user_id": user["id"], "username": user["username"]})

    return TokenResponse(
        access_token=token,
        user_id=user["id"],
        role=user["role"],
    )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db=Depends(get_db)):
    """Authenticate user and return JWT token.

    Args:
        request: Login credentials (username, password).
        db: Database connection.

    Returns:
        TokenResponse with JWT access token.

    Raises:
        HTTPException: 401 if credentials are invalid.
    """
    user = await authenticate_user(db, request.username, request.password)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(user["id"], user["role"])

    return TokenResponse(
        access_token=token,
        user_id=user["id"],
        role=user["role"],
    )


@router.get("/me", response_model=UserResponse)
async def get_profile(user: dict = Depends(get_current_user)):
    """Get the current authenticated user's profile.

    Args:
        user: Current user (injected by dependency).

    Returns:
        UserResponse with user profile data.
    """
    return UserResponse(**user)


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    """List all registered users (admin only).

    Args:
        admin: Admin user (enforced by dependency).
        db: Database connection.

    Returns:
        List of UserResponse objects.
    """
    users = await get_all_users(db)
    return [UserResponse(**u) for u in users]


@router.put("/users/{user_id}/sids", response_model=UserResponse)
async def assign_sids(
    user_id: str,
    request: SIDAssignRequest,
    admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    """Assign SIDs to a user (admin only).

    Replaces the user's existing SIDs with the provided list.

    Args:
        user_id: Target user ID.
        request: SID assignment data.
        admin: Admin user (enforced by dependency).
        db: Database connection.

    Returns:
        Updated UserResponse.

    Raises:
        HTTPException: 404 if user not found.
    """
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    await update_user_sids(db, user_id, request.sids)

    # Fetch updated user
    updated_user = await get_user_by_id(db, user_id)
    return UserResponse(**updated_user)
