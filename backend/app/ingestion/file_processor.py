"""PDF and document file processor.

Extracts text from uploaded files (PDF, TXT, Markdown), chunks them
using the MarkdownChunker, and prepares them for vector indexing
with ACL metadata (SRS §3.2A).

Usage:
    from app.ingestion.file_processor import FileProcessor

    processor = FileProcessor()
    chunks = await processor.process(file_path, filename, uploaded_by, allowed_sids)
"""

import hashlib
import logging
from pathlib import Path

from app.ingestion.confluence import DocumentChunk, MarkdownChunker

logger = logging.getLogger("app.ingestion.file_processor")


class FileProcessor:
    """Processes uploaded files into document chunks for indexing.

    Supports PDF, TXT, and Markdown files. Extracts text content,
    splits into semantically meaningful chunks, and tags with
    permission metadata.

    Attributes:
        chunker: MarkdownChunker instance for text splitting.
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown"}

    def __init__(self, max_chunk_chars: int = 1500, overlap_chars: int = 200):
        """Initialize the file processor.

        Args:
            max_chunk_chars: Maximum characters per chunk.
            overlap_chars: Character overlap between consecutive chunks.
        """
        self.chunker = MarkdownChunker(
            max_chunk_chars=max_chunk_chars,
            overlap_chars=overlap_chars,
        )

        logger.info(
            "FileProcessor initialized",
            extra={"max_chunk_chars": max_chunk_chars, "overlap_chars": overlap_chars},
        )

    def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from a PDF file using pypdf.

        Falls back to raw text extraction if OCR is unavailable.

        Args:
            file_path: Path to the PDF file.

        Returns:
            Extracted text content as a string.

        Raises:
            ImportError: If pypdf is not installed.
        """
        try:
            from pypdf import PdfReader
        except ImportError:
            logger.error("pypdf not installed. Install with: pip install pypdf")
            raise

        reader = PdfReader(file_path)
        pages_text = []

        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages_text.append(f"## Page {page_num + 1}\n\n{text.strip()}")

        full_text = "\n\n".join(pages_text)

        logger.info(
            "PDF text extracted",
            extra={
                "file_path": file_path,
                "page_count": len(reader.pages),
                "extracted_pages": len(pages_text),
                "text_length": len(full_text),
            },
        )

        return full_text

    def _extract_text_file(self, file_path: str) -> str:
        """Read text from a plain text or Markdown file.

        Args:
            file_path: Path to the text file.

        Returns:
            File content as a string.
        """
        path = Path(file_path)
        content = path.read_text(encoding="utf-8")

        logger.info(
            "Text file read",
            extra={
                "file_path": file_path,
                "text_length": len(content),
            },
        )

        return content

    def extract_text(self, file_path: str) -> str:
        """Extract text from a file based on its extension.

        Args:
            file_path: Path to the file.

        Returns:
            Extracted text content.

        Raises:
            ValueError: If the file extension is not supported.
            FileNotFoundError: If the file doesn't exist.
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type: {ext}. "
                f"Supported: {', '.join(sorted(self.SUPPORTED_EXTENSIONS))}"
            )

        if ext == ".pdf":
            return self._extract_pdf_text(file_path)
        else:
            return self._extract_text_file(file_path)

    async def process(
        self,
        file_path: str,
        filename: str,
        uploaded_by: str,
        allowed_sids: list[str] | None = None,
        denied_sids: list[str] | None = None,
    ) -> list[DocumentChunk]:
        """Process a file into document chunks for vector indexing.

        Args:
            file_path: Path to the uploaded file.
            filename: Original filename.
            uploaded_by: User ID of the uploader.
            allowed_sids: SIDs permitted to access the document.
            denied_sids: SIDs explicitly denied access.

        Returns:
            List of DocumentChunk objects with ACL metadata.
        """
        allowed_sids = allowed_sids or ["builtin\\everyone"]
        denied_sids = denied_sids or []

        logger.info(
            "Processing file",
            extra={
                "file_path": file_path,
                "file_name": filename,
                "uploaded_by": uploaded_by,
            },
        )

        # Extract text
        text = self.extract_text(file_path)

        if not text.strip():
            logger.warning("File produced no text content", extra={"file_name": filename})
            return []

        # Generate a stable page_id from filename
        file_hash = hashlib.sha256(filename.encode()).hexdigest()[:12]
        page_id = f"file_{file_hash}"

        # Chunk the text
        chunks = self.chunker.chunk(
            markdown_text=text,
            page_id=page_id,
            page_title=filename,
            space_key="uploads",
            source_url=f"file://uploads/{filename}",
        )

        # Apply ACL metadata
        for chunk in chunks:
            chunk.allowed_sids = allowed_sids.copy()
            chunk.denied_sids = denied_sids.copy()

        logger.info(
            "File processing complete",
            extra={
                "file_name": filename,
                "chunk_count": len(chunks),
                "text_length": len(text),
            },
        )

        return chunks
