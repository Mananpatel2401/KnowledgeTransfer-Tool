"""Tests for the RAG module — embedder, retriever, reranker, generator, and search endpoint."""

import pytest

from app.rag.schemas import SearchRequest, SearchResponse, Citation
from app.rag.embedder import Embedder
from app.rag.reranker import Reranker


class TestSchemas:
    """Tests for RAG Pydantic schemas."""

    def test_search_request(self):
        req = SearchRequest(query="How to deploy?")
        assert req.query == "How to deploy?"
        assert req.top_k == 5

    def test_search_request_custom_top_k(self):
        req = SearchRequest(query="test", top_k=10)
        assert req.top_k == 10

    def test_citation_model(self):
        c = Citation(source="confluence/page", text="sample text", score=0.9)
        assert c.source == "confluence/page"
        assert c.score == 0.9

    def test_search_response(self):
        resp = SearchResponse(
            answer="The answer is 42",
            citations=[Citation(source="src", text="txt", score=0.5)],
            query="question",
        )
        assert len(resp.citations) == 1


class TestEmbedder:
    """Tests for the embedding engine (mock mode)."""

    def test_embed_returns_vectors(self):
        embedder = Embedder()
        vecs = embedder.embed(["hello world", "test query"])
        assert len(vecs) == 2
        assert len(vecs[0]) == 48  # SHA384 = 48 bytes

    def test_embed_query_single(self):
        embedder = Embedder()
        vec = embedder.embed_query("test")
        assert isinstance(vec, list)
        assert len(vec) > 0

    def test_different_texts_different_vectors(self):
        embedder = Embedder()
        v1 = embedder.embed_query("hello")
        v2 = embedder.embed_query("goodbye")
        assert v1 != v2

    def test_same_text_same_vector(self):
        embedder = Embedder()
        v1 = embedder.embed_query("identical")
        v2 = embedder.embed_query("identical")
        assert v1 == v2


class TestReranker:
    """Tests for the cross-encoder reranker (fallback mode)."""

    def test_rerank_sorts_by_score(self):
        reranker = Reranker()
        chunks = [
            {"text": "low relevance", "score": 0.3},
            {"text": "high relevance", "score": 0.9},
            {"text": "mid relevance", "score": 0.6},
        ]
        result = reranker.rerank("query", chunks, top_k=2)
        assert len(result) == 2
        assert result[0]["score"] == 0.9
        assert result[1]["score"] == 0.6

    def test_rerank_empty_chunks(self):
        reranker = Reranker()
        assert reranker.rerank("query", [], top_k=5) == []

    def test_rerank_top_k_limit(self):
        reranker = Reranker()
        chunks = [{"text": f"chunk {i}", "score": i * 0.1} for i in range(10)]
        result = reranker.rerank("query", chunks, top_k=3)
        assert len(result) == 3


class TestSearchEndpoint:
    """Tests for the /api/v1/search endpoint."""

    @pytest.mark.asyncio
    async def test_search_requires_auth(self, client):
        response = await client.post("/api/v1/search", json={"query": "test"})
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_search_with_auth(self, client):
        # Register and get token
        reg = await client.post(
            "/api/v1/auth/register",
            json={"username": "searcher", "password": "search123456"},
        )
        token = reg.json()["access_token"]

        response = await client.post(
            "/api/v1/search",
            json={"query": "How do I set up the project?"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "citations" in data
        assert data["query"] == "How do I set up the project?"
