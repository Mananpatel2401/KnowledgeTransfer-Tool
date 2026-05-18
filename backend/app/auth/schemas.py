"""Pydantic schemas for authentication and user management.

Defines request/response models for registration, login,
token handling, and user profile management.
"""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Request model for user registration.

    Attributes:
        username: Unique username (3-50 chars).
        email: Optional email address.
        password: Password (min 6 chars).
    """

    username: str = Field(min_length=3, max_length=50)
    email: EmailStr | None = None
    password: str = Field(min_length=6)


class LoginRequest(BaseModel):
    """Request model for user login.

    Attributes:
        username: Username to authenticate.
        password: Password to verify.
    """

    username: str
    password: str


class TokenResponse(BaseModel):
    """Response model for authentication tokens.

    Attributes:
        access_token: JWT access token string.
        token_type: Token scheme (always 'bearer').
        user_id: Authenticated user's ID.
        role: User's role (admin/user).
    """

    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: str


class UserResponse(BaseModel):
    """Response model for user profile data.

    Attributes:
        id: User ID.
        username: Username.
        email: Email address.
        role: User role.
        is_active: Account active status.
        sids: Security identifiers assigned.
    """

    id: str
    username: str
    email: str | None = None
    role: str
    is_active: bool = True
    sids: list[str] = []


class UserUpdateRequest(BaseModel):
    """Request model for updating user profile.

    Attributes:
        email: New email address.
        role: New role (admin only).
        is_active: New active status (admin only).
    """

    email: EmailStr | None = None
    role: str | None = None
    is_active: bool | None = None


class SIDAssignRequest(BaseModel):
    """Request model for assigning SIDs to a user.

    Attributes:
        sids: List of SID strings to assign.
    """

    sids: list[str]
