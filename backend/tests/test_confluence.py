"""Tests for the Confluence ingestion pipeline."""

import pytest

from app.ingestion.confluence import ConfluenceIngester, DocumentChunk, MarkdownChunker


class TestMarkdownChunker:
    """Tests for the heading-aware Markdown chunker."""

    def setup_method(self):
        """Create a chunker instance for tests."""
        self.chunker = MarkdownChunker(max_chunk_chars=500, overlap_chars=50)

    def test_basic_chunking(self):
        """Verify basic Markdown is chunked correctly."""
        markdown = """# Introduction

This is the introduction section.

## Getting Started

Follow these steps to get started.

## Configuration

Configure the system by editing config.yaml.
"""
        chunks = self.chunker.chunk(
            markdown, page_id="101", page_title="Setup Guide",
            space_key="ENG", source_url="http://example.com/101"
        )

        assert len(chunks) >= 3
        assert all(isinstance(c, DocumentChunk) for c in chunks)
        assert chunks[0].page_id == "101"
        assert chunks[0].space_key == "ENG"

    def test_heading_hierarchy_preserved(self):
        """Verify heading hierarchy is tracked in heading_path."""
        markdown = """# Top Level

Some content.

## Sub Level

Sub content.

### Deep Level

Deep content here.
"""
        chunks = self.chunker.chunk(
            markdown, page_id="102", page_title="Hierarchy",
            space_key="ENG", source_url="http://example.com/102"
        )

        # Find the chunk with deep level content
        deep_chunks = [c for c in chunks if "Deep content" in c.content]
        assert len(deep_chunks) == 1
        assert "Deep Level" in deep_chunks[0].heading_path

    def test_empty_content_returns_empty(self):
        """Verify empty markdown returns no chunks."""
        chunks = self.chunker.chunk(
            "", page_id="103", page_title="Empty",
            space_key="ENG", source_url="http://example.com/103"
        )
        assert chunks == []

    def test_long_text_splitting(self):
        """Verify long sections are split into sub-chunks."""
        long_text = "# Title\n\n" + "This is a long sentence. " * 200
        chunker = MarkdownChunker(max_chunk_chars=200, overlap_chars=30)

        chunks = chunker.chunk(
            long_text, page_id="104", page_title="Long Doc",
            space_key="ENG", source_url="http://example.com/104"
        )

        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk.content) <= 250  # Allow some tolerance for boundary splits

    def test_content_hash_uniqueness(self):
        """Verify each chunk gets a unique content hash."""
        markdown = """# Section A

Content A is unique.

# Section B

Content B is different.
"""
        chunks = self.chunker.chunk(
            markdown, page_id="105", page_title="Unique",
            space_key="ENG", source_url="http://example.com/105"
        )

        hashes = [c.content_hash for c in chunks]
        assert len(hashes) == len(set(hashes))  # All unique

    def test_chunk_ids_are_sequential(self):
        """Verify chunk IDs follow a sequential pattern."""
        markdown = "# A\n\nContent A.\n\n# B\n\nContent B.\n\n# C\n\nContent C.\n"
        chunks = self.chunker.chunk(
            markdown, page_id="106", page_title="Seq",
            space_key="ENG", source_url="http://example.com/106"
        )

        for idx, chunk in enumerate(chunks):
            assert chunk.chunk_id == f"106_chunk_{idx:04d}"


class TestHtmlToMarkdown:
    """Tests for the HTML-to-Markdown converter."""

    def setup_method(self):
        """Create an ingester instance for testing HTML conversion."""
        self.ingester = ConfluenceIngester(
            confluence_url="https://test.atlassian.net",
            space_key="TEST",
            token="fake_token",
        )

    def test_heading_conversion(self):
        """Verify HTML headings convert to Markdown headings."""
        html = "<h1>Title</h1><h2>Subtitle</h2><h3>Section</h3>"
        md = self.ingester._html_to_markdown(html)
        assert "# Title" in md
        assert "## Subtitle" in md
        assert "### Section" in md

    def test_paragraph_conversion(self):
        """Verify HTML paragraphs are converted."""
        html = "<p>First paragraph.</p><p>Second paragraph.</p>"
        md = self.ingester._html_to_markdown(html)
        assert "First paragraph." in md
        assert "Second paragraph." in md

    def test_bold_and_italic(self):
        """Verify bold and italic formatting."""
        html = "<strong>bold text</strong> and <em>italic text</em>"
        md = self.ingester._html_to_markdown(html)
        assert "**bold text**" in md
        assert "*italic text*" in md

    def test_code_formatting(self):
        """Verify code formatting."""
        html = "<code>some_function()</code>"
        md = self.ingester._html_to_markdown(html)
        assert "`some_function()`" in md

    def test_link_conversion(self):
        """Verify hyperlinks are converted to Markdown links."""
        html = '<a href="https://example.com">Click here</a>'
        md = self.ingester._html_to_markdown(html)
        assert "[Click here](https://example.com)" in md

    def test_list_items(self):
        """Verify list items are converted."""
        html = "<ul><li>Item 1</li><li>Item 2</li></ul>"
        md = self.ingester._html_to_markdown(html)
        assert "- Item 1" in md
        assert "- Item 2" in md

    def test_empty_html_returns_empty(self):
        """Verify empty HTML returns empty string."""
        assert self.ingester._html_to_markdown("") == ""
        assert self.ingester._html_to_markdown(None) == ""

    def test_html_tags_stripped(self):
        """Verify unknown HTML tags are stripped."""
        html = "<div class='custom'><span>Plain text</span></div>"
        md = self.ingester._html_to_markdown(html)
        assert "Plain text" in md
        assert "<div" not in md
        assert "<span" not in md


class TestConfluenceIngester:
    """Tests for ConfluenceIngester initialization."""

    def test_initialization(self):
        """Verify ingester initializes with correct attributes."""
        ingester = ConfluenceIngester(
            confluence_url="https://company.atlassian.net/",
            space_key="ENG",
            token="test_token",
            auth_method="pat",
        )
        assert ingester.confluence_url == "https://company.atlassian.net"
        assert ingester.space_key == "ENG"
        assert ingester.auth_method == "pat"
        assert "builtin\\everyone" in ingester.allowed_sids

    def test_custom_sids(self):
        """Verify custom SIDs are applied."""
        ingester = ConfluenceIngester(
            confluence_url="https://test.net",
            space_key="PRIV",
            token="token",
            allowed_sids=["group_engineers", "role_lead"],
        )
        assert ingester.allowed_sids == ["group_engineers", "role_lead"]

    def test_url_trailing_slash_stripped(self):
        """Verify trailing slash is removed from URL."""
        ingester = ConfluenceIngester(
            confluence_url="https://test.net///",
            space_key="TEST",
            token="token",
        )
        assert ingester.confluence_url == "https://test.net"
