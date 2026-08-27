# FastAPI Vibe

A small FastAPI backend for an AI chat application with JWT-based auth, health checks, provider abstraction, SQLite persistence, and request-scoped logging.

## Repository layout

- backend/ — FastAPI application, tests, and Python dependency configuration
- frontend/ — minimal Vue 3 + TypeScript frontend foundation
- docs/ — architecture, API, and decision notes
- postman/ — API request collections and local environment examples
- AGENTS.md — AI engineering guidance for this repo

## Backend commands

From the backend directory:

- `uv sync`
- `uv run python -m pytest -v`
- `uv run uvicorn fastapi_vibe.app:app --reload`

## Frontend commands

From the frontend directory:

- `npm install`
- `npm run dev`
- `npm run build`
- `npm run lint`

Set the frontend API base URL in a local environment file:

- `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1`

## Notes

- Keep all application behavior unchanged during the repo reorganization.
- Health and readiness endpoints remain public.
- Authenticated AI routes remain protected by JWT validation.
- The frontend communicates with the backend via the existing JWT auth flow at `/api/v1/auth/token`.
