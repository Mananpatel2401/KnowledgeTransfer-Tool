"""Tests for the FastAPI application core endpoints."""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Verify the /health endpoint returns 200 with correct payload."""
    response = await client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "service" in data


@pytest.mark.asyncio
async def test_health_check_has_request_id(client):
    """Verify responses include X-Request-ID header from middleware."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert "x-request-id" in response.headers
    assert len(response.headers["x-request-id"]) == 36  # UUID format


@pytest.mark.asyncio
async def test_health_check_has_response_time(client):
    """Verify responses include X-Response-Time-Ms header."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert "x-response-time-ms" in response.headers
    duration = float(response.headers["x-response-time-ms"])
    assert duration >= 0


@pytest.mark.asyncio
async def test_system_info(client):
    """Verify the /api/v1/info endpoint returns system config."""
    response = await client.get("/api/v1/info")
    assert response.status_code == 200

    data = response.json()
    assert "app_name" in data
    assert "version" in data
    assert "qdrant_host" in data
    assert "ollama_host" in data


@pytest.mark.asyncio
async def test_docs_available(client):
    """Verify the OpenAPI docs endpoint is accessible."""
    response = await client.get("/docs")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_openapi_schema(client):
    """Verify the OpenAPI JSON schema is accessible."""
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    data = response.json()
    assert "openapi" in data
    assert "paths" in data
    assert "/health" in data["paths"]
    assert "/api/v1/info" in data["paths"]
