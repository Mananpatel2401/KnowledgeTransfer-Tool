"""Tests for file upload processing and ingestion router."""

import pytest
from pathlib import Path

from app.ingestion.file_processor import FileProcessor
from app.ingestion.confluence import DocumentChunk


class TestFileProcessor:
    """Tests for the FileProcessor class."""

    def setup_method(self):
        """Create a processor instance."""
        self.processor = FileProcessor(max_chunk_chars=500, overlap_chars=50)

    def test_supported_extensions(self):
        """Verify supported file extensions are defined."""
        assert ".pdf" in FileProcessor.SUPPORTED_EXTENSIONS
        assert ".txt" in FileProcessor.SUPPORTED_EXTENSIONS
        assert ".md" in FileProcessor.SUPPORTED_EXTENSIONS
        assert ".markdown" in FileProcessor.SUPPORTED_EXTENSIONS

    def test_extract_text_file(self, tmp_path):
        """Verify text extraction from a .txt file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("Hello, this is a test document.\nSecond line.")

        text = self.processor.extract_text(str(test_file))
        assert "Hello, this is a test document." in text
        assert "Second line." in text

    def test_extract_markdown_file(self, tmp_path):
        """Verify text extraction from a .md file."""
        test_file = tmp_path / "test.md"
        test_file.write_text("# Heading\n\nSome content here.\n\n## Subheading\n\nMore content.")

        text = self.processor.extract_text(str(test_file))
        assert "# Heading" in text
        assert "Some content here." in text

    def test_extract_unsupported_type(self, tmp_path):
        """Verify ValueError for unsupported file types."""
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("fake content")

        with pytest.raises(ValueError, match="Unsupported file type"):
            self.processor.extract_text(str(test_file))

    def test_extract_file_not_found(self):
        """Verify FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError):
            self.processor.extract_text("/nonexistent/file.txt")

    @pytest.mark.asyncio
    async def test_process_txt_file(self, tmp_path):
        """Verify full processing of a text file."""
        test_file = tmp_path / "guide.txt"
        test_file.write_text(
            "# Setup Guide\n\nFollow these steps to configure the system.\n\n"
            "## Step 1\n\nInstall dependencies.\n\n"
            "## Step 2\n\nConfigure environment variables."
        )

        chunks = await self.processor.process(
            file_path=str(test_file),
            filename="guide.txt",
            uploaded_by="user_001",
            allowed_sids=["group_engineers"],
        )

        assert len(chunks) > 0
        assert all(isinstance(c, DocumentChunk) for c in chunks)
        assert all(c.allowed_sids == ["group_engineers"] for c in chunks)

    @pytest.mark.asyncio
    async def test_process_empty_file(self, tmp_path):
        """Verify empty file returns no chunks."""
        test_file = tmp_path / "empty.txt"
        test_file.write_text("")

        chunks = await self.processor.process(
            file_path=str(test_file),
            filename="empty.txt",
            uploaded_by="user_001",
        )

        assert chunks == []

    @pytest.mark.asyncio
    async def test_process_applies_denied_sids(self, tmp_path):
        """Verify denied_sids are applied to chunks."""
        test_file = tmp_path / "secret.md"
        test_file.write_text("# Secret\n\nClassified information here.")

        chunks = await self.processor.process(
            file_path=str(test_file),
            filename="secret.md",
            uploaded_by="admin",
            allowed_sids=["group_leadership"],
            denied_sids=["group_interns"],
        )

        assert len(chunks) > 0
        assert all(c.denied_sids == ["group_interns"] for c in chunks)


class TestIngestionRouter:
    """Tests for the ingestion API endpoints."""

    @pytest.mark.asyncio
    async def test_upload_txt_file(self, client, tmp_path):
        """Verify file upload endpoint processes a text file."""
        response = await client.post(
            "/api/v1/ingest/upload",
            files={"file": ("test.txt", b"# Hello\n\nThis is test content.", "text/plain")},
            data={"allowed_sids": '["builtin\\\\everyone"]', "denied_sids": "[]"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == "test.txt"
        assert data["status"] in ["completed", "failed"]

    @pytest.mark.asyncio
    async def test_upload_unsupported_file(self, client):
        """Verify upload rejects unsupported file types."""
        response = await client.post(
            "/api/v1/ingest/upload",
            files={"file": ("test.xlsx", b"fake data", "application/vnd.ms-excel")},
        )

        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_confluence_sync_config(self, client):
        """Verify Confluence sync configuration endpoint."""
        response = await client.post(
            "/api/v1/ingest/confluence/sync",
            json={
                "space_key": "ENG",
                "confluence_url": "https://company.atlassian.net",
                "token": "pat_token_123",
                "sync_interval_minutes": 30,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["space_key"] == "ENG"
        assert data["sync_interval_minutes"] == 30
        assert data["id"].startswith("conf_")

    @pytest.mark.asyncio
    async def test_meeting_bot_dispatch(self, client):
        """Verify meeting bot dispatch endpoint."""
        response = await client.post(
            "/api/v1/ingest/meeting/dispatch",
            json={
                "meeting_url": "https://meet.google.com/abc-def-ghi",
                "platform": "meet",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["platform"] == "meet"
        assert data["status"] == "pending"
        assert data["id"].startswith("rec_")

    @pytest.mark.asyncio
    async def test_upload_invalid_sids_json(self, client):
        """Verify upload rejects invalid SID JSON."""
        response = await client.post(
            "/api/v1/ingest/upload",
            files={"file": ("test.txt", b"content", "text/plain")},
            data={"allowed_sids": "not_valid_json"},
        )

        assert response.status_code == 400
        assert "Invalid SID JSON" in response.json()["detail"]
