# Backend (Python / FastAPI)

## Purpose
Holds the authoritative game simulation and game-state storage. The frontend calls the backend over HTTP.

## Run (dev)
```bash
cd backend
# Ensure python3-venv is installed on your distro first.
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

## Notes
- API base path: `/api`
- OpenAPI docs: `/docs`
