"""Confluence page ingestion pipeline.

Fetches pages from Confluence spaces, converts HTML to Markdown,
splits into chunks, and prepares them for vector indexing with
ACL metadata (SRS §1.3, §3.2B).

Usage:
    from app.ingestion.confluence import ConfluenceIngester

    ingester = ConfluenceIngester(
        confluence_url="https://company.atlassian.net",
        space_key="ENG",
        token="pat_xxx",
    )
    chunks = await ingester.sync()
"""

import hashlib
import logging
import re
from dataclasses import dataclass, field

from app.ingestion.schemas import ConfluenceSyncConfigRequest

logger = logging.getLogger("app.ingestion.confluence")


@dataclass
class DocumentChunk:
    """A chunk of document text prepared for vector indexing.

    Attributes:
        chunk_id: Unique identifier for this chunk.
        page_id: Source Confluence page ID.
        page_title: Title of the source page.
        space_key: Confluence space key.
        heading_path: Hierarchy of headings leading to this chunk.
        content: The text content of the chunk.
        content_hash: SHA-256 hash of the content for dedup.
        source_url: URL to the original Confluence page.
        allowed_sids: SIDs permitted to access this chunk.
        denied_sids: SIDs explicitly denied access.
    """

    chunk_id: str
    page_id: str
    page_title: str
    space_key: str
    heading_path: list[str]
    content: str
    content_hash: str
    source_url: str
    allowed_sids: list[str] = field(default_factory=lambda: ["builtin\\everyone"])
    denied_sids: list[str] = field(default_factory=list)


class MarkdownChunker:
    """Splits Markdown text into semantic chunks by headings.

    Preserves document structure by tracking the heading hierarchy
    and splitting at heading boundaries. Ensures chunks don't exceed
    the configured maximum token size.

    Attributes:
        max_chunk_chars: Maximum characters per chunk.
        overlap_chars: Character overlap between consecutive chunks.
    """

    def __init__(self, max_chunk_chars: int = 1500, overlap_chars: int = 200):
        """Initialize the chunker.

        Args:
            max_chunk_chars: Maximum characters per chunk.
            overlap_chars: Overlap between consecutive chunks for context.
        """
        self.max_chunk_chars = max_chunk_chars
        self.overlap_chars = overlap_chars

    def chunk(self, markdown_text: str, page_id: str, page_title: str,
              space_key: str, source_url: str) -> list[DocumentChunk]:
        """Split markdown text into chunks by heading boundaries.

        Args:
            markdown_text: The full Markdown text to chunk.
            page_id: Source page identifier.
            page_title: Title of the source page.
            space_key: Confluence space key.
            source_url: URL to the original page.

        Returns:
            List of DocumentChunk objects ready for indexing.
        """
        if not markdown_text.strip():
            return []

        sections = self._split_by_headings(markdown_text)
        chunks = []

        for section in sections:
            heading_path = section["heading_path"]
            text = section["content"].strip()

            if not text:
                continue

            # Split long sections into sub-chunks
            sub_texts = self._split_long_text(text)

            for idx, sub_text in enumerate(sub_texts):
                content_hash = hashlib.sha256(sub_text.encode()).hexdigest()[:16]
                chunk_id = f"{page_id}_chunk_{len(chunks):04d}"

                chunks.append(DocumentChunk(
                    chunk_id=chunk_id,
                    page_id=page_id,
                    page_title=page_title,
                    space_key=space_key,
                    heading_path=heading_path,
                    content=sub_text,
                    content_hash=content_hash,
                    source_url=source_url,
                ))

        logger.info(
            "Markdown chunked",
            extra={
                "page_id": page_id,
                "page_title": page_title,
                "chunk_count": len(chunks),
            },
        )

        return chunks

    def _split_by_headings(self, markdown_text: str) -> list[dict]:
        """Split markdown by heading markers into sections.

        Args:
            markdown_text: Raw markdown text.

        Returns:
            List of dicts with 'heading_path' and 'content' keys.
        """
        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        sections = []
        current_headings: dict[int, str] = {}
        last_end = 0

        for match in heading_pattern.finditer(markdown_text):
            # Capture content before this heading
            if last_end < match.start():
                content = markdown_text[last_end:match.start()]
                heading_path = [
                    current_headings[level]
                    for level in sorted(current_headings.keys())
                ]
                sections.append({
                    "heading_path": heading_path.copy(),
                    "content": content,
                })

            # Update heading hierarchy
            level = len(match.group(1))
            title = match.group(2).strip()
            current_headings[level] = title

            # Clear deeper headings
            for deeper_level in list(current_headings.keys()):
                if deeper_level > level:
                    del current_headings[deeper_level]

            last_end = match.end()

        # Capture remaining content
        if last_end < len(markdown_text):
            heading_path = [
                current_headings[level]
                for level in sorted(current_headings.keys())
            ]
            sections.append({
                "heading_path": heading_path.copy(),
                "content": markdown_text[last_end:],
            })

        return sections

    def _split_long_text(self, text: str) -> list[str]:
        """Split text exceeding max_chunk_chars into overlapping sub-chunks.

        Args:
            text: Text to split.

        Returns:
            List of text sub-chunks.
        """
        if len(text) <= self.max_chunk_chars:
            return [text]

        sub_chunks = []
        start = 0

        while start < len(text):
            end = start + self.max_chunk_chars

            # Try to break at a paragraph or sentence boundary
            if end < len(text):
                # Look for paragraph break
                para_break = text.rfind("\n\n", start, end)
                if para_break > start + self.max_chunk_chars // 2:
                    end = para_break + 2
                else:
                    # Look for sentence break
                    sent_break = text.rfind(". ", start, end)
                    if sent_break > start + self.max_chunk_chars // 2:
                        end = sent_break + 2

            sub_chunks.append(text[start:end].strip())
            start = end - self.overlap_chars

        return sub_chunks


class ConfluenceIngester:
    """Ingests pages from a Confluence space into document chunks.

    Handles fetching pages via the Confluence REST API,
    converting HTML to Markdown, chunking, and preparing
    metadata for vector indexing.

    Attributes:
        confluence_url: Base URL of the Confluence instance.
        space_key: Target space key.
        token: Authentication token.
        auth_method: Authentication method ('pat' or 'oauth2').
    """

    def __init__(
        self,
        confluence_url: str,
        space_key: str,
        token: str,
        auth_method: str = "pat",
        allowed_sids: list[str] | None = None,
    ):
        """Initialize the Confluence ingester.

        Args:
            confluence_url: Base URL of the Confluence instance.
            space_key: Target space key to sync.
            token: Authentication token (PAT or OAuth2).
            auth_method: Authentication method.
            allowed_sids: Default SIDs for ingested documents.
        """
        self.confluence_url = confluence_url.rstrip("/")
        self.space_key = space_key
        self.token = token
        self.auth_method = auth_method
        self.allowed_sids = allowed_sids or ["builtin\\everyone"]
        self.chunker = MarkdownChunker()
        self._client = None

        logger.info(
            "ConfluenceIngester initialized",
            extra={
                "confluence_url": self.confluence_url,
                "space_key": self.space_key,
                "auth_method": self.auth_method,
            },
        )

    def _get_client(self):
        """Lazy-load the Atlassian Confluence API client.

        Returns:
            Confluence API client instance.
        """
        if self._client is None:
            try:
                from atlassian import Confluence

                self._client = Confluence(
                    url=self.confluence_url,
                    token=self.token,
                )
                logger.info("Confluence API client initialized")
            except ImportError:
                logger.warning(
                    "atlassian-python-api not installed. "
                    "Install with: pip install atlassian-python-api"
                )
                raise

        return self._client

    def _html_to_markdown(self, html_content: str) -> str:
        """Convert Confluence HTML storage format to Markdown.

        Strips HTML tags and converts common elements to Markdown
        equivalents, preserving document structure.

        Args:
            html_content: Raw HTML content from Confluence.

        Returns:
            Markdown-formatted text.
        """
        if not html_content:
            return ""

        text = html_content

        # Convert headings
        for i in range(6, 0, -1):
            text = re.sub(
                rf'<h{i}[^>]*>(.*?)</h{i}>',
                rf'{"#" * i} \1\n\n',
                text,
                flags=re.DOTALL | re.IGNORECASE,
            )

        # Convert common elements
        text = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n\n', text, flags=re.DOTALL)
        text = re.sub(r'<br\s*/?>', '\n', text)
        text = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', text, flags=re.DOTALL)
        text = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', text, flags=re.DOTALL)
        text = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', text, flags=re.DOTALL)
        text = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', text, flags=re.DOTALL)
        text = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r'[\2](\1)', text, flags=re.DOTALL)

        # Strip remaining HTML tags
        text = re.sub(r'<[^>]+>', '', text)

        # Clean up whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = text.strip()

        return text

    async def fetch_pages(self) -> list[dict]:
        """Fetch all pages from the configured Confluence space.

        Returns:
            List of page dicts with 'id', 'title', 'body', 'url' keys.
        """
        import asyncio

        client = self._get_client()

        def _fetch():
            pages = []
            start = 0
            limit = 25

            while True:
                results = client.get_all_pages_from_space(
                    self.space_key,
                    start=start,
                    limit=limit,
                    expand="body.storage",
                )

                if not results:
                    break

                for page in results:
                    body_html = page.get("body", {}).get("storage", {}).get("value", "")
                    page_url = f"{self.confluence_url}/wiki/spaces/{self.space_key}/pages/{page['id']}"

                    pages.append({
                        "id": str(page["id"]),
                        "title": page["title"],
                        "body": body_html,
                        "url": page_url,
                    })

                if len(results) < limit:
                    break
                start += limit

            return pages

        loop = asyncio.get_event_loop()
        pages = await loop.run_in_executor(None, _fetch)

        logger.info(
            "Pages fetched from Confluence",
            extra={
                "space_key": self.space_key,
                "page_count": len(pages),
            },
        )

        return pages

    async def sync(self) -> list[DocumentChunk]:
        """Run the full Confluence sync pipeline.

        Fetches pages, converts to Markdown, chunks, and returns
        document chunks ready for vector indexing.

        Returns:
            List of DocumentChunk objects with ACL metadata.
        """
        logger.info("Starting Confluence sync", extra={"space_key": self.space_key})

        pages = await self.fetch_pages()
        all_chunks: list[DocumentChunk] = []

        for page in pages:
            markdown = self._html_to_markdown(page["body"])

            chunks = self.chunker.chunk(
                markdown_text=markdown,
                page_id=page["id"],
                page_title=page["title"],
                space_key=self.space_key,
                source_url=page["url"],
            )

            # Apply ACL metadata
            for chunk in chunks:
                chunk.allowed_sids = self.allowed_sids.copy()

            all_chunks.extend(chunks)

        logger.info(
            "Confluence sync complete",
            extra={
                "space_key": self.space_key,
                "pages_processed": len(pages),
                "total_chunks": len(all_chunks),
            },
        )

        return all_chunks
