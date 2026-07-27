# Green Vector Mission Control

AI Decision Intelligence for Sustainable Flight Dispatch.

## Architecture

This is a full-stack monorepo managed by `pnpm` workspaces.

- **Frontend (`apps/web`)**: React 19, Vite, TypeScript, Tailwind CSS, shadcn/ui.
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
   uv venv
   # Depending on OS, activate the virtual environment:
   # .venv\Scripts\activate (Windows)
   # source .venv/bin/activate (macOS/Linux)
   uv pip install -r pyproject.toml # or uv add depending on setup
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