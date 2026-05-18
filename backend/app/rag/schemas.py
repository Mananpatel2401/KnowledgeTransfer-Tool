"""Pydantic schemas for the RAG module.

Defines request/response models for search queries and answers.
"""

from __future__ import annotations
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """Request model for RAG search query.

    Attributes:
        query: User's natural language question.
        top_k: Max chunks to retrieve from vector DB.
    """
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    """A source citation for a RAG answer.

    Attributes:
        source: Document source path/URL.
        text: Relevant text snippet.
        score: Relevance score (0-1).
    """
    source: str
    text: str
    score: float = 0.0


class SearchResponse(BaseModel):
    """Response model for RAG search results.

    Attributes:
        answer: Generated answer text with inline citations.
        citations: List of source citations.
        query: Original query string.
    """
    answer: str
    citations: list[Citation] = []
    query: str
