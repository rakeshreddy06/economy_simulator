# Contracts (Backend ↔ Frontend)

## Contract source of truth
The backend publishes an OpenAPI schema at:
- `http://localhost:8000/openapi.json`

This schema is the **only** shared contract between:
- `backend/` (Python simulation + HTTP API)
- `frontend/` (TypeScript/React UI)

## Keeping isolation
- Do not import backend Python code into the frontend.
- Frontend should only depend on HTTP JSON responses and its own `frontend/src/api/types.ts`.

## Future improvement (optional)
Generate frontend types from OpenAPI (instead of hand-maintained types):
- Use a tool like `openapi-typescript` against `/openapi.json`
- Commit the generated types into `frontend/src/api/` (still isolated; just generated)

