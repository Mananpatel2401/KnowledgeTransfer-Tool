"""LLM response generator using Ollama or Gemini.

Assembles system prompts with reranked context chunks and
generates cited answers via local Ollama or Gemini API (SRS §5.3).
"""

import logging
import json

logger = logging.getLogger("app.rag.generator")

SYSTEM_PROMPT = """You are a helpful knowledge transfer assistant. Answer the user's question using ONLY the provided context chunks. If the context doesn't contain enough information, say so clearly.

Rules:
1. Cite your sources using [1], [2], etc. matching the chunk numbers.
2. Be concise and accurate.
3. If you don't know the answer from the context, say "I don't have enough information to answer that."

Context Chunks:
{context}"""


class Generator:
    """LLM response generator using Ollama."""

    def __init__(self, ollama_host: str = "localhost", ollama_port: int = 11434, model: str = "llama3"):
        self._host = ollama_host
        self._port = ollama_port
        self._model = model

    def _build_prompt(self, query: str, chunks: list[dict]) -> tuple[str, str]:
        """Build system and user prompts from query and context.

        Returns:
            Tuple of (system_prompt, user_prompt).
        """
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("source", "unknown")
            text = chunk.get("text", "")
            context_parts.append(f"[{i}] Source: {source}\n{text}")

        context = "\n\n".join(context_parts)
        system = SYSTEM_PROMPT.format(context=context)
        return system, query

    async def generate(self, query: str, chunks: list[dict]) -> str:
        """Generate a cited answer using the LLM.

        Args:
            query: User's question.
            chunks: Reranked context chunks.

        Returns:
            Generated answer string with citations.
        """
        if not chunks:
            return "I don't have any relevant documents to answer your question."

        system_prompt, user_prompt = self._build_prompt(query, chunks)

        try:
            import httpx
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"http://{self._host}:{self._port}/api/chat",
                    json={
                        "model": self._model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "stream": False,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("message", {}).get("content", "No response generated.")
                else:
                    logger.warning("Ollama returned non-200", extra={"status": response.status_code})
        except Exception as e:
            logger.warning("Ollama not available, using template fallback", extra={"error": str(e)})

        # Fallback: return context summary
        answer_parts = ["Based on the available documents:\n"]
        for i, chunk in enumerate(chunks[:3], 1):
            text = chunk.get("text", "")[:200]
            answer_parts.append(f"[{i}] {text}...")
        return "\n\n".join(answer_parts)
