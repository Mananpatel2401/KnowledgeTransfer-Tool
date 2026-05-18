"""Database connection and session management.

Manages async SQLite connections using aiosqlite with WAL mode
for concurrent read support. Provides the database lifecycle
(init, get session, close) and schema initialization.

Usage:
    from app.database import init_db, get_db

    # At startup
    await init_db()

    # In route handlers (via dependency injection)
    async def my_route(db = Depends(get_db)):
        await db.execute("SELECT ...")
"""

import logging
from pathlib import Path

import aiosqlite

from app.config import settings

logger = logging.getLogger("app.database")

# Module-level connection reference
_db_connection: aiosqlite.Connection | None = None


# ── SQL Schema (SRS §2.1) ────────────────────────────────
SCHEMA_SQL = """
-- Enable WAL mode for concurrent reads
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- Users table: stores login credentials and role assignments
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    hashed_password TEXT NOT NULL,
    role TEXT CHECK(role IN ('admin', 'user')) NOT NULL DEFAULT 'user',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- User Security Identifiers: permission tags for document access control
CREATE TABLE IF NOT EXISTS user_sids (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    sid TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, sid)
);

-- Confluence sync configurations: stores connection details per space
CREATE TABLE IF NOT EXISTS confluence_sync_configs (
    id TEXT PRIMARY KEY,
    space_key TEXT UNIQUE NOT NULL,
    confluence_url TEXT NOT NULL,
    auth_method TEXT CHECK(auth_method IN ('pat', 'oauth2')) NOT NULL,
    encrypted_token TEXT NOT NULL,
    sync_interval_minutes INTEGER NOT NULL DEFAULT 60,
    last_synced_at TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Document sync state: tracks page-level versioning for incremental sync
CREATE TABLE IF NOT EXISTS doc_sync_state (
    page_id TEXT PRIMARY KEY,
    source TEXT NOT NULL DEFAULT 'confluence',
    last_updated_timestamp TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    synced_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Ingestion jobs: tracks file upload and processing status
CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    status TEXT CHECK(status IN ('pending', 'processing', 'completed', 'failed')) NOT NULL DEFAULT 'pending',
    chunk_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    uploaded_by TEXT NOT NULL,
    allowed_sids TEXT NOT NULL DEFAULT '["builtin\\\\everyone"]',
    denied_sids TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY(uploaded_by) REFERENCES users(id)
);

-- Meeting recordings: tracks bot-captured meeting audio processing
CREATE TABLE IF NOT EXISTS meeting_recordings (
    id TEXT PRIMARY KEY,
    meeting_url TEXT NOT NULL,
    platform TEXT CHECK(platform IN ('zoom', 'teams', 'meet')) NOT NULL,
    status TEXT CHECK(status IN ('pending', 'recording', 'transcribing', 'completed', 'failed')) NOT NULL DEFAULT 'pending',
    audio_file_path TEXT,
    transcript_chunk_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    requested_by TEXT NOT NULL,
    allowed_sids TEXT NOT NULL DEFAULT '["builtin\\\\everyone"]',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY(requested_by) REFERENCES users(id)
);

-- Create indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_user_sids_user_id ON user_sids(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sids_sid ON user_sids(sid);
CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_status ON ingestion_jobs(status);
CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_uploaded_by ON ingestion_jobs(uploaded_by);
CREATE INDEX IF NOT EXISTS idx_meeting_recordings_status ON meeting_recordings(status);
CREATE INDEX IF NOT EXISTS idx_doc_sync_state_source ON doc_sync_state(source);
"""

# ── Seed data ─────────────────────────────────────────────
SEED_SQL = """
-- Insert default admin user (password: 'admin123' — change in production)
-- bcrypt hash of 'admin123'
INSERT OR IGNORE INTO users (id, username, email, hashed_password, role)
VALUES (
    'usr_00000000_admin',
    'admin',
    'admin@localhost',
    '$2b$12$2QT/6i7oneqmD6k6wgIHc.BWfuhLPK9Ddkils22VMlZoT9eeIRDFi',
    'admin'
);

-- Assign default SIDs to admin
INSERT OR IGNORE INTO user_sids (user_id, sid) VALUES ('usr_00000000_admin', 'builtin\\everyone');
INSERT OR IGNORE INTO user_sids (user_id, sid) VALUES ('usr_00000000_admin', 'role_admin');
"""


async def init_db() -> None:
    """Initialize the database: create tables, indexes, and seed data.

    Creates the SQLite database file if it doesn't exist,
    enables WAL mode, creates all tables from the schema,
    and inserts default seed data.
    """
    global _db_connection

    db_path = Path(settings.SQLITE_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Initializing database", extra={"db_path": str(db_path)})

    _db_connection = await aiosqlite.connect(str(db_path))
    _db_connection.row_factory = aiosqlite.Row

    # Execute schema
    await _db_connection.executescript(SCHEMA_SQL)
    await _db_connection.commit()

    # Seed default data
    await _db_connection.executescript(SEED_SQL)
    await _db_connection.commit()

    # Verify tables were created
    cursor = await _db_connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [row[0] for row in await cursor.fetchall()]

    logger.info(
        "Database initialized successfully",
        extra={"tables": tables, "db_path": str(db_path)},
    )


async def get_db() -> aiosqlite.Connection:
    """Get the active database connection.

    Returns:
        aiosqlite.Connection: Active database connection.

    Raises:
        RuntimeError: If the database has not been initialized.
    """
    if _db_connection is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _db_connection


async def close_db() -> None:
    """Close the database connection gracefully."""
    global _db_connection
    if _db_connection is not None:
        await _db_connection.close()
        _db_connection = None
        logger.info("Database connection closed")
