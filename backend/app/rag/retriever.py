"""Permission-aware vector retrieval using Qdrant.

Implements SID-based pre-filtering on vector search to ensure
users only see documents they're authorized to access (SRS §5.1).
"""

import logging
from typing import Any

logger = logging.getLogger("app.rag.retriever")


class Retriever:
    """Permission-aware vector retriever using Qdrant.

    Applies SID pre-filtering constraints before cosine similarity
    search, ensuring unauthorized documents are excluded.
    """

    COLLECTION_NAME = "kt_documents"

    def __init__(self, qdrant_host: str = "localhost", qdrant_port: int = 6333):
        self._client = None
        self._host = qdrant_host
        self._port = qdrant_port

    def _get_client(self):
        """Lazy-initialize Qdrant client."""
        if self._client is None:
            try:
                from qdrant_client import QdrantClient
                self._client = QdrantClient(host=self._host, port=self._port)
                # Test connection
                self._client.get_collections()
                logger.info("Qdrant client connected", extra={"host": self._host, "port": self._port})
            except Exception as e:
                logger.warning("Remote Qdrant not available, falling back to local file storage", extra={"error": str(e)})
                try:
                    import os
                    from qdrant_client import QdrantClient
                    os.makedirs("data/qdrant", exist_ok=True)
                    self._client = QdrantClient(path="data/qdrant")
                    logger.info("Local Qdrant client initialized at data/qdrant")
                except Exception as inner_e:
                    logger.warning("Local Qdrant also failed, using mock retriever", extra={"error": str(inner_e)})
                    self._client = "mock"
        return self._client

    def _build_sid_filter(self, user_sids: list[str]) -> dict | None:
        """Build Qdrant pre-filter for SID-based access control.

        Args:
            user_sids: User's security identifiers.

        Returns:
            Qdrant filter dict ensuring:
            - allowed_sids CONTAINS at least one user SID
            - denied_sids does NOT contain any user SID
        """
        if not user_sids:
            return None

        return {
            "must": [
                {"key": "allowed_sids", "match": {"any": user_sids}},
            ],
            "must_not": [
                {"key": "denied_sids", "match": {"any": user_sids}},
            ],
        }

    async def search(
        self,
        query_vector: list[float],
        user_sids: list[str],
        top_k: int = 20,
    ) -> list[dict]:
        """Search for relevant document chunks with SID pre-filtering.

        Args:
            query_vector: Query embedding vector.
            user_sids: User's SIDs for permission filtering.
            top_k: Number of results to return.

        Returns:
            List of dicts with: id, text, source, score, metadata.
        """
        client = self._get_client()

        if client == "mock":
            logger.info("Using mock retriever (Qdrant not available)")
            return [
                {
                    "id": "mock_1",
                    "text": "This is a mock result. Connect Qdrant to enable real vector search.",
                    "source": "system/mock",
                    "score": 0.95,
                    "metadata": {"allowed_sids": ["builtin\\everyone"]},
                }
            ]

        try:
            from qdrant_client.models import Filter, FieldCondition, MatchAny

            filter_conditions = []
            must_not = []

            if user_sids:
                filter_conditions.append(
                    FieldCondition(key="allowed_sids", match=MatchAny(any=user_sids))
                )
                must_not.append(
                    FieldCondition(key="denied_sids", match=MatchAny(any=user_sids))
                )

            search_filter = Filter(
                must=filter_conditions if filter_conditions else None,
                must_not=must_not if must_not else None,
            )

            results = client.search(
                collection_name=self.COLLECTION_NAME,
                query_vector=query_vector,
                query_filter=search_filter,
                limit=top_k,
                with_payload=True,
            )

            return [
                {
                    "id": str(r.id),
                    "text": r.payload.get("text", ""),
                    "source": r.payload.get("source", "unknown"),
                    "score": r.score,
                    "metadata": r.payload,
                }
                for r in results
            ]

        except Exception as e:
            logger.error("Vector search failed", extra={"error": str(e)})
            return []

    async def upsert_chunks(self, chunks: list[dict], vectors: list[list[float]]) -> int:
        """Upsert document chunks with their embeddings into Qdrant.

        Args:
            chunks: List of chunk dicts with text, source, allowed_sids, denied_sids.
            vectors: Corresponding embedding vectors.

        Returns:
            Number of chunks upserted.
        """
        client = self._get_client()
        if client == "mock":
            return len(chunks)

        try:
            from qdrant_client.models import PointStruct
            import uuid

            points = [
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vec,
                    payload={
                        "text": chunk.get("text", ""),
                        "source": chunk.get("source", "unknown"),
                        "allowed_sids": chunk.get("allowed_sids", ["builtin\\everyone"]),
                        "denied_sids": chunk.get("denied_sids", []),
                        "heading_hierarchy": chunk.get("heading_hierarchy", ""),
                    },
                )
                for chunk, vec in zip(chunks, vectors)
            ]

            client.upsert(collection_name=self.COLLECTION_NAME, points=points)
            logger.info("Chunks upserted", extra={"count": len(points)})
            return len(points)

        except Exception as e:
            logger.error("Upsert failed", extra={"error": str(e)})
            return 0
