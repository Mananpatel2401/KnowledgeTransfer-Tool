"""Tests for the authentication system — JWT, registration, login, and RBAC."""

import pytest

from app.auth.service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    """Tests for bcrypt password hashing and verification."""

    def test_hash_password_returns_string(self):
        """Verify hash_password returns a non-empty string."""
        hashed = hash_password("test_password")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_verify_correct_password(self):
        """Verify correct password matches hash."""
        password = "secure_password_123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_incorrect_password(self):
        """Verify incorrect password does not match hash."""
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_is_unique_per_call(self):
        """Verify each hash is unique (different salts)."""
        password = "same_password"
        h1 = hash_password(password)
        h2 = hash_password(password)
        assert h1 != h2
        assert verify_password(password, h1) is True
        assert verify_password(password, h2) is True


class TestJWTTokens:
    """Tests for JWT token creation and decoding."""

    def test_create_and_decode_token(self):
        """Verify token can be created and decoded."""
        token = create_access_token("usr_123", "user")
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "usr_123"
        assert payload["role"] == "user"

    def test_decode_invalid_token(self):
        """Verify invalid tokens return None."""
        result = decode_access_token("invalid.token.string")
        assert result is None

    def test_decode_tampered_token(self):
        """Verify tampered tokens return None."""
        token = create_access_token("usr_123", "user")
        tampered = token[:-5] + "XXXXX"
        result = decode_access_token(tampered)
        assert result is None

    def test_token_contains_role(self):
        """Verify token contains role claim."""
        token = create_access_token("usr_admin", "admin")
        payload = decode_access_token(token)
        assert payload["role"] == "admin"


class TestAuthRoutes:
    """Tests for authentication API endpoints."""

    @pytest.mark.asyncio
    async def test_register_user(self, client):
        """Verify user registration creates account and returns token."""
        response = await client.post(
            "/api/v1/auth/register",
            json={"username": "testuser", "password": "test123456", "email": "test@example.com"},
        )
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["role"] == "user"

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self, client):
        """Verify duplicate registration returns 409."""
        await client.post(
            "/api/v1/auth/register",
            json={"username": "duplicate_user", "password": "pass123456"},
        )
        response = await client.post(
            "/api/v1/auth/register",
            json={"username": "duplicate_user", "password": "pass654321"},
        )
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_register_short_password(self, client):
        """Verify short password returns 422 validation error."""
        response = await client.post(
            "/api/v1/auth/register",
            json={"username": "newuser", "password": "short"},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_login_success(self, client):
        """Verify successful login returns token."""
        # Register first
        await client.post(
            "/api/v1/auth/register",
            json={"username": "loginuser", "password": "login123456"},
        )
        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "loginuser", "password": "login123456"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client):
        """Verify invalid credentials return 401."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "nonexistent", "password": "wrong"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_profile_authenticated(self, client):
        """Verify authenticated user can get their profile."""
        # Register and get token
        reg = await client.post(
            "/api/v1/auth/register",
            json={"username": "profileuser", "password": "profile123456"},
        )
        token = reg.json()["access_token"]

        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "profileuser"
        assert data["role"] == "user"

    @pytest.mark.asyncio
    async def test_get_profile_unauthenticated(self, client):
        """Verify unauthenticated request returns 401."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_admin_login_and_list_users(self, client):
        """Verify admin can list all users."""
        # Login as admin (seeded in database)
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        assert login_resp.status_code == 200
        admin_token = login_resp.json()["access_token"]

        # List users
        response = await client.get(
            "/api/v1/auth/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        users = response.json()
        assert isinstance(users, list)
        assert len(users) >= 1  # At least the admin user

    @pytest.mark.asyncio
    async def test_non_admin_cannot_list_users(self, client):
        """Verify non-admin users cannot list all users."""
        reg = await client.post(
            "/api/v1/auth/register",
            json={"username": "regularuser", "password": "regular123456"},
        )
        token = reg.json()["access_token"]

        response = await client.get(
            "/api/v1/auth/users",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
