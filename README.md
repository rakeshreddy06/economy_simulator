# Economy Supremacy (Turn-Based Economy Strategy)

## Structure
- `backend/` — Python FastAPI server (simulation + game state)
- `frontend/` — React + TypeScript UI (turn-based controls + dashboards)
- `contracts/` — API contract notes (OpenAPI is source of truth)
- `GAME_DESIGN.md` — design document and roadmap
- `technical_design.md` — technical design decisions + append-only design log
- `skills/tech-design-updater/` — Codex skill to keep `technical_design.md` updated

## Run (dev)

### Prerequisites (Linux)
- Python 3.10+
- `python3-venv`
- Node.js 18+
- npm 9+

### One command
```bash
./run_linux.sh
```

### 1) Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### 2) Frontend
```bash
cd frontend
npm install
npm run dev
```

Open the UI at `http://localhost:5173`.
