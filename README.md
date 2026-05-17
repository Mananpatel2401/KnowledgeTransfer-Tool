# 🧠 Knowledge Transfer Platform

> **FOSS-First Intelligent Onboarding & Knowledge Transfer Tool**

An open-source, self-hosted platform that ingests meeting recordings, Confluence pages, and uploaded documents into a permission-aware RAG pipeline — enabling new hires to ask natural-language questions and receive cited, permission-filtered answers.

## 🏗️ Architecture

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Backend API** | FastAPI + Uvicorn | Auth, ingestion orchestration, RAG engine |
| **User Frontend** | React (Vite) + Tailwind | Chat Q&A portal with citation viewer |
| **Admin Frontend** | React (Vite) + Tailwind | Upload, sync config, user permissions |
| **Database** | SQLite (WAL mode) | User credentials, sync state, configs |
| **Vector DB** | Qdrant (Docker) | 384-dim embeddings with SID-based filtering |
| **LLM** | Ollama (Llama 3 / Mistral) | Local inference for answer generation |
| **Speech-to-Text** | Faster-Whisper + Pyannote | Meeting transcription & speaker diarization |
| **Embeddings** | all-MiniLM-L6-v2 | Local text embedding model |

## 🚀 Quick Start

```bash
# Clone
git clone https://github.com/Mananpatel2401/KnowledgeTransfer-Tool.git
cd KnowledgeTransfer-Tool

# Start all services
docker compose up --build

# Services:
# - Backend API:      http://localhost:8000
# - User Frontend:    http://localhost:3000
# - Admin Frontend:   http://localhost:3001
# - Qdrant Dashboard: http://localhost:6333/dashboard
```

## 📁 Project Structure

```
backend/           → FastAPI application (Python 3.11+)
user-frontend/     → React Q&A Portal (Vite + Tailwind)
admin-frontend/    → React Admin Panel (Vite + Tailwind)
docs/              → SRS, requirements, architecture documentation
docker-compose.yml → Orchestrates all services
```

## 📋 Development

See [BOARD.md](BOARD.md) for the task board and [CLAUDE.md](CLAUDE.md) for development guidelines.

### Branch Strategy

- `main` → production releases
- `dev` → integration testing
- `feat/*` → feature branches → merge to `dev`

## 📄 License

MIT