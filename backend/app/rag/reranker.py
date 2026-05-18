"""Cross-encoder reranker for search results.

Reranks the top-K retrieved chunks using BAAI/bge-reranker-base
to select the most relevant results (SRS §5.3).
"""

import logging

logger = logging.getLogger("app.rag.reranker")


class Reranker:
    """Cross-encoder reranker using bge-reranker-base."""

    MODEL_NAME = "BAAI/bge-reranker-base"

    def __init__(self):
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
                self._model = CrossEncoder(self.MODEL_NAME)
                logger.info("Reranker model loaded", extra={"model": self.MODEL_NAME})
            except ImportError:
                logger.warning("CrossEncoder not available, using score-based fallback")
                self._model = "mock"

    def rerank(self, query: str, chunks: list[dict], top_k: int = 5) -> list[dict]:
        """Rerank retrieved chunks by relevance to query.

        Args:
            query: Original search query.
            chunks: Retrieved chunks with 'text' and 'score' keys.
            top_k: Number of top results to return.

        Returns:
            Top-K reranked chunks sorted by relevance.
        """
        if not chunks:
            return []

        self._load_model()

        if self._model == "mock":
            sorted_chunks = sorted(chunks, key=lambda c: c.get("score", 0), reverse=True)
            return sorted_chunks[:top_k]

        pairs = [(query, c["text"]) for c in chunks]
        scores = self._model.predict(pairs)

        for chunk, score in zip(chunks, scores):
            chunk["rerank_score"] = float(score)

        reranked = sorted(chunks, key=lambda c: c["rerank_score"], reverse=True)
        return reranked[:top_k]
