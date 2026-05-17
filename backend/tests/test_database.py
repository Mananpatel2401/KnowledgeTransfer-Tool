"""Tests for database initialization and schema."""

import os
import tempfile

import pytest
import aiosqlite

from app.config import settings


@pytest.fixture(autouse=True)
async def temp_db(tmp_path):
    """Create a temporary database for each test.

    Uses a temp directory so tests don't affect the real database.
    """
    original_path = settings.SQLITE_DB_PATH
    test_db_path = str(tmp_path / "test_kt.db")
    settings.SQLITE_DB_PATH = test_db_path

    yield test_db_path

    settings.SQLITE_DB_PATH = original_path

    # Cleanup module-level connection
    from app import database
    if database._db_connection is not None:
        await database._db_connection.close()
        database._db_connection = None


@pytest.mark.asyncio
async def test_init_db_creates_tables(temp_db):
    """Verify init_db creates all expected tables."""
    from app.database import init_db, close_db

    await init_db()

    # Connect directly to verify
    async with aiosqlite.connect(temp_db) as db:
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in await cursor.fetchall()]

    expected_tables = [
        "confluence_sync_configs",
        "doc_sync_state",
        "ingestion_jobs",
        "meeting_recordings",
        "user_sids",
        "users",
    ]

    for table in expected_tables:
        assert table in tables, f"Table '{table}' not found in database"

    await close_db()


@pytest.mark.asyncio
async def test_init_db_seeds_admin_user(temp_db):
    """Verify init_db creates the default admin user."""
    from app.database import init_db, close_db

    await init_db()

    async with aiosqlite.connect(temp_db) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, username, role FROM users WHERE username = 'admin'"
        )
        admin = await cursor.fetchone()

    assert admin is not None
    assert admin[1] == "admin"
    assert admin[2] == "admin"

    await close_db()


@pytest.mark.asyncio
async def test_init_db_seeds_admin_sids(temp_db):
    """Verify init_db assigns default SIDs to admin user."""
    from app.database import init_db, close_db

    await init_db()

    async with aiosqlite.connect(temp_db) as db:
        cursor = await db.execute(
            "SELECT sid FROM user_sids WHERE user_id = 'usr_00000000_admin' ORDER BY sid"
        )
        sids = [row[0] for row in await cursor.fetchall()]

    assert "builtin\\everyone" in sids
    assert "role_admin" in sids

    await close_db()


@pytest.mark.asyncio
async def test_wal_mode_enabled(temp_db):
    """Verify SQLite is running in WAL journal mode."""
    from app.database import init_db, close_db

    await init_db()

    async with aiosqlite.connect(temp_db) as db:
        cursor = await db.execute("PRAGMA journal_mode")
        mode = (await cursor.fetchone())[0]

    assert mode == "wal"

    await close_db()


@pytest.mark.asyncio
async def test_foreign_keys_enabled(temp_db):
    """Verify foreign key constraints are enabled."""
    from app.database import init_db, get_db, close_db

    await init_db()

    db = await get_db()
    cursor = await db.execute("PRAGMA foreign_keys")
    fk_status = (await cursor.fetchone())[0]

    assert fk_status == 1

    await close_db()


@pytest.mark.asyncio
async def test_get_db_raises_without_init():
    """Verify get_db raises RuntimeError if database not initialized."""
    from app import database
    database._db_connection = None

    from app.database import get_db

    with pytest.raises(RuntimeError, match="Database not initialized"):
        await get_db()


@pytest.mark.asyncio
async def test_users_table_schema(temp_db):
    """Verify the users table has the expected columns."""
    from app.database import init_db, close_db

    await init_db()

    async with aiosqlite.connect(temp_db) as db:
        cursor = await db.execute("PRAGMA table_info(users)")
        columns = {row[1]: row[2] for row in await cursor.fetchall()}

    expected_columns = {
        "id": "TEXT",
        "username": "TEXT",
        "email": "TEXT",
        "hashed_password": "TEXT",
        "role": "TEXT",
        "is_active": "INTEGER",
        "created_at": "TEXT",
        "updated_at": "TEXT",
    }

    for col_name, col_type in expected_columns.items():
        assert col_name in columns, f"Column '{col_name}' missing from users table"
        assert columns[col_name] == col_type, (
            f"Column '{col_name}' type mismatch: expected {col_type}, got {columns[col_name]}"
        )

    await close_db()


@pytest.mark.asyncio
async def test_ingestion_jobs_status_constraint(temp_db):
    """Verify the ingestion_jobs status CHECK constraint works."""
    from app.database import init_db, close_db

    await init_db()

    async with aiosqlite.connect(temp_db) as db:
        # Valid status should work
        await db.execute(
            """INSERT INTO ingestion_jobs (id, filename, file_type, uploaded_by, status)
               VALUES ('test1', 'test.pdf', 'pdf', 'usr_00000000_admin', 'pending')"""
        )
        await db.commit()

        # Invalid status should fail
        with pytest.raises(Exception):
            await db.execute(
                """INSERT INTO ingestion_jobs (id, filename, file_type, uploaded_by, status)
                   VALUES ('test2', 'test.pdf', 'pdf', 'usr_00000000_admin', 'invalid_status')"""
            )

    await close_db()
