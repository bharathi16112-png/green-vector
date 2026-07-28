# Green Vector Mission Control

AI Decision Intelligence for Sustainable Flight Dispatch.

## Architecture

This is a full-stack monorepo managed by `pnpm` workspaces.

- **Frontend (`apps/web`)**: React 19, Vite, TypeScript, Tailwind CSS.
- **Backend (`apps/api`)**: FastAPI, Python 3.12, Supabase.
- **Packages**:
  - `packages/shared`: Shared utilities.
  - `packages/types`: TypeScript definitions.
  - `packages/agents`: AI Agent configurations.

## Installation

### Prerequisites
- Node.js (v20+)
- `pnpm`
- Python 3.12+
- `uv` package manager

### Setup

1. **Install Frontend Dependencies:**
   ```bash
   pnpm install
   ```

2. **Setup Backend:**
   ```bash
   cd apps/api
   uv sync
   ```

### Running Locally

**Frontend:**
```bash
cd apps/web
pnpm dev
```

**Backend:**
```bash
cd apps/api
uv run uvicorn app.main:app --reload
```


## Module Status

| Module | Status | Scope |
|--------|--------|-------|
| 01–04 | ✅ Complete | Mock orchestration pipeline, agents, schemas, scenario generation |
| 05 | ✅ Complete | LangGraph graph builder/executor/nodes; LLM integration (Gemini); MissionProvider cache |
| 05.1 | ✅ Complete | CachedMissionProvider, compound cache key |
| **06** | ✅ **Complete** | **DatabaseMissionProvider, persistent decisions, timeline integration, StateManager, governance services** |
| 07 | 🔜 Planned | Real data integrations (NOAA, ECMWF, BADA/Piano-X, Eurocontrol SWIM) |
| 08 | 🔜 Planned | Full Mission Replay |

## Module 06 Highlights

**Decision Persistence Platform** transforms Green Vector from an AI demonstration into an enterprise decision-support system:

✅ **DatabaseMissionProvider** — Durable state across restarts (SQLAlchemy async, SQLite dev / Postgres prod)  
✅ **Dispatcher Decision Persistence** — Append-only audit trail with immutable `DispatcherDecisionRecord`  
✅ **Timeline Integration** — Fixed 3 latent bugs; `audit.decisions` now populated from DB  
✅ **Governance Services** — 4 new endpoints: `/decisions`, `/audit`, `/governance`, `/recommendation-versions`  
✅ **StateManager** — Read-only LangGraph checkpoint access (Module 08 replay foundation)  
✅ **Repository Pattern** — `MissionRepository` + `DecisionRepository` (zero SQL outside repo layer)  

**Architecture Compliance**: All existing ADRs preserved. Zero breaking changes. 75 tests passing.

See `engineering/adr/009-module06-decision-persistence.md` for full details.

## Database

Module 06 introduces persistent storage via SQLAlchemy async:

**Tables**:
- `mission_state_cache` — Serialised `MissionState` JSON documents
- `dispatcher_decisions` — Immutable audit log (append-only)

**Auto-initialisation**: Tables are created automatically on app startup via the lifespan hook in `main.py`. No manual migration required for local development.

**Production**: Use Alembic for schema migrations (already in `pyproject.toml` dependencies).

**Environment Variables** (`.env`):
```bash
DATABASE_URL=sqlite:///./dev.db          # Local SQLite
SUPABASE_URL=                            # Production Postgres
SUPABASE_ANON_KEY=
```

## Testing

Run the full test suite:
```bash
cd apps/api
uv run pytest tests/
```

Module 06 added 40+ new tests covering:
- Repository serialisation/deserialisation round-trips
- DatabaseMissionProvider DB hit/miss/invalidate cycles
- Decision persistence end-to-end flows
- Timeline mapper bug fixes (3 regression tests)
- Governance mapper correctness

All tests use in-memory SQLite — no external dependencies, no cleanup required.
