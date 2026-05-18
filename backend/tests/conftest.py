"""Shared test fixtures for backend tests."""

import os
import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def db_session(tmp_path):
    """Set up a temporary database session.

    Creates a fresh temporary database for the test, initializes it,
    and tears it down after.

    Yields:
        The database path string.
    """
    db_path = str(tmp_path / "test.db")
    os.environ["SQLITE_DB_PATH"] = db_path

    # Reload config to pick up new SQLITE_DB_PATH
    import app.config
    app.config.settings = app.config.Settings()

    # Reset and init database
    import app.database
    app.database._db_connection = None
    await app.database.init_db()
    yield db_path
    await app.database.close_db()

    os.environ.pop("SQLITE_DB_PATH", None)


@pytest.fixture
async def client(db_session):
    """Create an async test client for the FastAPI application.

    Depends on db_session to ensure database is initialized.

    Yields:
        AsyncClient: Configured test client.
    """
    from app.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
