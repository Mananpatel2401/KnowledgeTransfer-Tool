"""Authentication service — JWT creation, password hashing, user CRUD.

Provides the business logic layer for authentication operations
including bcrypt password hashing, JWT token generation/validation,
and user management queries against SQLite.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings

logger = logging.getLogger("app.auth.service")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt.

    Args:
        password: Plain text password.

    Returns:
        Bcrypt hash string.
    """
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a bcrypt hash.

    Args:
        password: Plain text password.
        hashed: Bcrypt hash to verify against.

    Returns:
        True if password matches, False otherwise.
    """
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: str, role: str) -> str:
    """Create a JWT access token.

    Args:
        user_id: User ID to encode in the token.
        role: User role to encode in the token.

    Returns:
        Encoded JWT string.
    """
    expire = datetime.now(tz=timezone.utc) + timedelta(
        minutes=settings.JWT_EXPIRATION_MINUTES
    )
    payload = {
        "sub": user_id,
        "role": role,
        "exp": expire,
        "iat": datetime.now(tz=timezone.utc),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    logger.info(
        "Access token created",
        extra={"user_id": user_id, "role": role},
    )

    return token


def decode_access_token(token: str) -> dict | None:
    """Decode and validate a JWT access token.

    Args:
        token: JWT string to decode.

    Returns:
        Decoded payload dict, or None if invalid/expired.
    """
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning("Invalid token", extra={"error": str(e)})
        return None


async def create_user(db, username: str, password: str, email: str | None = None, role: str = "user") -> dict:
    """Create a new user in the database.

    Args:
        db: Database connection.
        username: Unique username.
        password: Plain text password (will be hashed).
        email: Optional email address.
        role: User role (default: 'user').

    Returns:
        Dict with user data.

    Raises:
        ValueError: If username already exists.
    """
    # Check existing
    cursor = await db.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    )
    if await cursor.fetchone():
        raise ValueError(f"Username '{username}' already exists")

    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    hashed = hash_password(password)

    await db.execute(
        """INSERT INTO users (id, username, email, hashed_password, role)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, username, email, hashed, role),
    )

    # Assign default SID
    await db.execute(
        "INSERT INTO user_sids (user_id, sid) VALUES (?, ?)",
        (user_id, "builtin\\everyone"),
    )
    await db.commit()

    logger.info(
        "User created",
        extra={"user_id": user_id, "username": username, "role": role},
    )

    return {"id": user_id, "username": username, "email": email, "role": role, "is_active": True}


async def authenticate_user(db, username: str, password: str) -> dict | None:
    """Authenticate a user by username and password.

    Args:
        db: Database connection.
        username: Username to authenticate.
        password: Password to verify.

    Returns:
        User dict if authenticated, None otherwise.
    """
    cursor = await db.execute(
        "SELECT id, username, email, hashed_password, role, is_active FROM users WHERE username = ?",
        (username,),
    )
    row = await cursor.fetchone()

    if not row:
        return None

    user_id, uname, email, hashed, role, is_active = row

    if not is_active:
        logger.warning("Login attempt on inactive account", extra={"username": username})
        return None

    if not verify_password(password, hashed):
        return None

    logger.info("User authenticated", extra={"user_id": user_id, "username": username})

    return {"id": user_id, "username": uname, "email": email, "role": role, "is_active": bool(is_active)}


async def get_user_by_id(db, user_id: str) -> dict | None:
    """Fetch a user by their ID.

    Args:
        db: Database connection.
        user_id: User ID to look up.

    Returns:
        User dict or None if not found.
    """
    cursor = await db.execute(
        "SELECT id, username, email, role, is_active FROM users WHERE id = ?",
        (user_id,),
    )
    row = await cursor.fetchone()
    if not row:
        return None

    uid, username, email, role, is_active = row

    # Fetch SIDs
    sid_cursor = await db.execute(
        "SELECT sid FROM user_sids WHERE user_id = ?", (user_id,)
    )
    sids = [r[0] for r in await sid_cursor.fetchall()]

    return {
        "id": uid,
        "username": username,
        "email": email,
        "role": role,
        "is_active": bool(is_active),
        "sids": sids,
    }


async def get_all_users(db) -> list[dict]:
    """Fetch all users from the database.

    Args:
        db: Database connection.

    Returns:
        List of user dicts.
    """
    cursor = await db.execute(
        "SELECT id, username, email, role, is_active FROM users ORDER BY username"
    )
    rows = await cursor.fetchall()

    users = []
    for row in rows:
        uid, username, email, role, is_active = row
        sid_cursor = await db.execute(
            "SELECT sid FROM user_sids WHERE user_id = ?", (uid,)
        )
        sids = [r[0] for r in await sid_cursor.fetchall()]
        users.append({
            "id": uid,
            "username": username,
            "email": email,
            "role": role,
            "is_active": bool(is_active),
            "sids": sids,
        })

    return users


async def update_user_sids(db, user_id: str, sids: list[str]) -> None:
    """Replace a user's SID assignments.

    Args:
        db: Database connection.
        user_id: User to update.
        sids: New list of SIDs (replaces existing).
    """
    await db.execute("DELETE FROM user_sids WHERE user_id = ?", (user_id,))
    for sid in sids:
        await db.execute(
            "INSERT INTO user_sids (user_id, sid) VALUES (?, ?)",
            (user_id, sid),
        )
    await db.commit()

    logger.info("User SIDs updated", extra={"user_id": user_id, "sids": sids})
