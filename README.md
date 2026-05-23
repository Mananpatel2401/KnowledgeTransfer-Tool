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

You can run this project either fully containerized using Docker, or locally (natively) on your machine.

### Method 1: Using Docker (Recommended)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed.

```bash
# Clone the repository
git clone https://github.com/Mananpatel2401/KnowledgeTransfer-Tool.git
cd KnowledgeTransfer-Tool

# Start all services (Backend, Frontends, Qdrant Vector DB, Ollama)
docker compose up --build
```

### Method 2: Local Execution (Without Docker)

If you do not have Docker installed, you can run the components natively. The application will automatically fall back to using a local file-based vector database (`data/qdrant`) instead of a Docker container.

**1. Setup & Start Backend (Python 3.11+)**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --host 0.0.0.0
```

**2. Start User Q&A Portal (Node.js)**
```bash
# In a new terminal window
cd user-frontend
npm install
npm run dev
```

**3. Start Admin Panel (Node.js)**
```bash
# In a new terminal window
cd admin-frontend
npm install
npm run dev
```

**Optional: Install Ollama**
For the AI LLM response generation, install [Ollama](https://ollama.com/) on your local machine and run `ollama pull llama3`. If not installed, the app will gracefully fall back to returning raw document excerpts.

---

## 🌐 Services Overview

Once running, access the services at:
- **User Q&A Portal:** [http://localhost:3000](http://localhost:3000)
- **Admin Control Panel:** [http://localhost:3001](http://localhost:3001)
- **Backend API & Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Qdrant Dashboard (Docker only):** [http://localhost:6333/dashboard](http://localhost:6333/dashboard)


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