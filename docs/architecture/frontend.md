# Frontend architecture

This frontend is intentionally minimal and intentionally independent from the Python backend.

## Purpose

The frontend provides a lightweight client for:

- login and token-based auth
- system/dashboard status views
- a chat interface for the protected AI endpoints

## Design principles

- Vue 3 + TypeScript + Vite for a simple SPA foundation
- native fetch for the initial API client
- no Pinia, no Redux, no TanStack Query, and no heavy app frameworks
- backend API contracts remain unchanged

## Local development

- Backend runs on http://127.0.0.1:8000
- Frontend dev server runs on http://127.0.0.1:5173
- CORS must allow the Vite origin for local browser requests

## Security note

Only public config should be placed in Vite environment variables. Secrets must never be stored in frontend .env files.
