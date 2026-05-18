"""Text embedding engine using sentence-transformers.

Generates 384-dimensional embeddings using all-MiniLM-L6-v2
for document chunks and search queries (SRS §5).
"""

import logging
from functools import lru_cache

logger = logging.getLogger("app.rag.embedder")


class Embedder:
    """Text embedding engine using sentence-transformers.

    Lazy-loads the model on first use to avoid startup overhead.
    """

    MODEL_NAME = "all-MiniLM-L6-v2"
    DIMENSION = 384

    def __init__(self):
        self._model = None

    def _load_model(self):
        """Lazy-load the sentence-transformers model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.MODEL_NAME)
                logger.info("Embedding model loaded", extra={"model": self.MODEL_NAME})
            except ImportError:
                logger.warning("sentence-transformers not installed, using mock embedder")
                self._model = "mock"

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of embedding vectors (384-dim each).
        """
        self._load_model()
        if self._model == "mock":
            import hashlib
            results = []
            for t in texts:
                h = hashlib.sha384(t.encode()).digest()
                vec = [b / 255.0 for b in h]
                results.append(vec)
            return results

        embeddings = self._model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a single query.

        Args:
            query: Search query string.

        Returns:
            384-dimensional embedding vector.
        """
        return self.embed([query])[0]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    """Get or create the singleton embedder instance."""
    return Embedder()
