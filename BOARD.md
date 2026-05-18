# BOARD.md — Task Board

> **Last updated**: 2026-05-17
> **SRS Reference**: [docs/SRS.md](docs/SRS.md)

---

## Phase 1: MVP Core (Infrastructure + Ingestion)

| # | Task | Status | Branch | Depends On |
|---|------|--------|--------|------------|
| 1.0 | Repo scaffolding + Docker Compose | ✅ Done | `feat/repo-scaffold` | — |
| 1.1 | FastAPI skeleton + structured logging | ✅ Done | `feat/backend-skeleton` | 1.0 |
| 1.2 | SQLite schema + init script | ✅ Done | `feat/backend-database` | 1.1 |
| 1.3 | Speech pipeline (Whisper + Pyannote) | ✅ Done | `feat/backend-transcription` | 1.0 |
| 1.4 | Confluence ingestion pipeline | ✅ Done | `feat/backend-confluence` | 1.1 |
| 1.5 | File upload + PDF processing | ✅ Done | `feat/backend-upload` | 1.1 |

## Phase 2: Dual Frontends + Auth

| # | Task | Status | Branch | Depends On |
|---|------|--------|--------|------------|
| 2.1 | JWT auth system | ✅ Done | `feat/backend-auth` | 1.2 |
| 2.2 | User Frontend scaffold | ✅ Done | `feat/user-frontend-scaffold` | 1.0 |
| 2.3 | User Frontend chat + citations | ✅ Done | `feat/user-frontend-chat` | 2.1, 2.2 |
| 2.4 | Admin Frontend scaffold | ✅ Done | `feat/admin-frontend-scaffold` | 1.0 |
| 2.5 | Admin ingestion UI | ✅ Done | `feat/admin-frontend-ingestion` | 2.1, 2.4 |
| 2.6 | Admin permissions UI | ✅ Done | `feat/admin-frontend-permissions` | 2.1, 2.4 |

## Phase 3: RAG + Security + Verification

| # | Task | Status | Branch | Depends On |
|---|------|--------|--------|------------|
| 3.1 | Permission-aware vector retrieval | ✅ Done | `feat/backend-rag` | 1.5, 2.1 |
| 3.2 | Reranker + LLM generation | ✅ Done | `feat/backend-reranker` | 3.1 |
| 3.3 | E2E browser tests | 🔲 Backlog | `feat/e2e-tests` | 2.3, 2.5 |
| 3.4 | Integration testing | 🔲 Backlog | `feat/integration-tests` | 3.2, 3.3 |

---

## Legend

| Icon | Meaning |
|------|---------|
| 🔲 | Backlog |
| 🔄 | In Progress |
| ✅ | Done |
| 🚫 | Blocked |