"""Tests for the FastAPI application health endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Verify the /health endpoint returns 200 with correct payload."""
    response = await client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_docs_available(client):
    """Verify the OpenAPI docs endpoint is accessible."""
    response = await client.get("/docs")
    assert response.status_code == 200
