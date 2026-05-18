"""RAG search API route.

Provides the /api/v1/search endpoint that orchestrates the full
RAG pipeline: embed → retrieve → rerank → generate (SRS §5).
"""

import logging
from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_user
from app.rag.schemas import SearchRequest, SearchResponse, Citation
from app.rag.embedder import get_embedder
from app.rag.retriever import Retriever
from app.rag.reranker import Reranker
from app.rag.generator import Generator
from app.config import settings

logger = logging.getLogger("app.rag.router")

router = APIRouter(prefix="/api/v1", tags=["RAG Search"])

_retriever = Retriever(qdrant_host=settings.QDRANT_HOST, qdrant_port=settings.QDRANT_PORT)
_reranker = Reranker()
_generator = Generator(ollama_host=settings.OLLAMA_HOST, ollama_port=settings.OLLAMA_PORT)


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest, user: dict = Depends(get_current_user)):
    """Execute permission-aware RAG search pipeline.

    Pipeline: Embed query → Qdrant ANN search with SID filter →
    Cross-encoder rerank → LLM generation with citations.

    Args:
        request: Search query and parameters.
        user: Authenticated user (for SID filtering).

    Returns:
        SearchResponse with answer and citations.
    """
    user_sids = user.get("sids", ["builtin\\everyone"])

    logger.info("RAG search started", extra={
        "query": request.query, "user_id": user.get("id"), "sids": user_sids,
    })

    # 1. Embed query
    embedder = get_embedder()
    query_vector = embedder.embed_query(request.query)

    # 2. Retrieve with SID pre-filtering (top 20)
    retrieved = await _retriever.search(query_vector, user_sids, top_k=20)

    # 3. Rerank to top-K
    reranked = _reranker.rerank(request.query, retrieved, top_k=request.top_k)

    # 4. Generate answer
    answer = await _generator.generate(request.query, reranked)

    # 5. Build citations
    citations = [
        Citation(source=c.get("source", "unknown"), text=c.get("text", "")[:300], score=c.get("score", 0))
        for c in reranked
    ]

    logger.info("RAG search completed", extra={
        "retrieved": len(retrieved), "reranked": len(reranked),
    })

    return SearchResponse(answer=answer, citations=citations, query=request.query)
