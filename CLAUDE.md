# CLAUDE.md — Project Instructions

## Project

**FOSS-First Intelligent Knowledge Transfer Platform (POC)**
An open-source, self-hosted onboarding and knowledge transfer tool that ingests meeting recordings, Confluence pages, and uploaded documents into a permission-aware RAG pipeline — enabling new hires to ask natural-language questions and receive cited answers.

## Architecture

```
                    ┌─────────────────────┐
                    │   DUAL FRONTENDS    │
                    └────────┬────────────┘
               ┌─────────────┴─────────────┐
               ▼                            ▼
    ┌──────────────────┐        ┌──────────────────┐
    │  User Q&A Portal │        │ Admin Control    │
    │  (React + Vite)  │        │ Panel (React)    │
    └────────┬─────────┘        └────────┬─────────┘
             └─────────────┬─────────────┘
                           ▼
              ┌────────────────────────┐
              │   FastAPI Backend      │
              │   (Python 3.11+)       │
              └────────────────────────┘
                    │            │
        ┌───────────┘            └───────────┐
        ▼                                    ▼
   ┌──────────┐                      ┌──────────────┐
   │  SQLite  │                      │   Qdrant     │
   │  (WAL)   │                      │   (Docker)   │
   └──────────┘                      └──────────────┘
```

- **Backend**: FastAPI + Uvicorn (Python 3.11+), SQLite (WAL mode), Qdrant (local Docker), Ollama
- **User Frontend**: React (Vite) + Tailwind CSS — Q&A chat portal for new hires
- **Admin Frontend**: React (Vite) + Tailwind CSS — Control panel for uploads, sync, permissions
- **Infrastructure**: Docker Compose (100% local, zero licensing cost)

## Monorepo Structure

```
backend/           → FastAPI application
user-frontend/     → React Q&A Portal (Vite + Tailwind)
admin-frontend/    → React Admin Panel (Vite + Tailwind)
docs/              → SRS, requirements, architecture docs
docker-compose.yml → Orchestrates all services
```

## Code Standards

### Python (Backend)
- PEP 8 compliance, enforced via `ruff`
- Type hints on all function signatures
- Pydantic v2 for all schemas (request/response models)
- Structured JSON logging via `python-json-logger`
- Google-style docstrings
- No bare `except:` blocks — always catch specific exceptions
- Async-first: use `async def` for all route handlers

### JavaScript/React (Frontends)
- ESLint + Prettier
- Functional components only — no class components
- Hooks-only state management
- JSDoc comments on exported functions
- API layer abstracted into `src/api/` — no raw fetch in components

## Branch Strategy

- `main` → production-ready releases only
- `dev` → integration testing branch
- `feat/*` → feature branches (merge to `dev` via PR)
- `fix/*` → bug fix branches (merge to `dev` via PR)
- `hotfix/*` → critical production fixes (merge to `main` + cherry-pick to `dev`)
- **Never commit directly to `main` or `dev`**

## Commit Convention

```
<type>(<scope>): <description>
```

Types: `feat`, `fix`, `chore`, `refactor`, `test`, `docs`, `style`, `ci`
Scopes: `backend`, `user-frontend`, `admin-frontend`, `docker`, `docs`

**Always verify functionality before committing** — run lint, tests, and dev server smoke test.

## Key Domain Concepts

- **SIDs**: Security Identifiers — permission tags assigned to users and documents
- **RAG**: Retrieval-Augmented Generation with pre-filtering by SIDs and cross-encoder reranking
- **ACL Tags**: `allowed_sids` / `denied_sids` metadata on every document chunk in Qdrant
- **Diarization**: Speaker identification in meeting transcripts via Pyannote.audio
- **Ingestion Sources**: PDF uploads, Confluence pages, meeting recordings (via Puppeteer bot)

## SRS Reference

Full specification: `docs/SRS.md`