# Frontend integration notes

## Base URL

The frontend should read the backend URL from the Vite environment:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Authentication flow

1. POST username and password to /api/v1/auth/token
2. Store the returned JWT in browser storage for the dev app
3. Attach the token as `Authorization: Bearer <token>` on protected requests
4. Redirect to /login on 401 responses

## Protected endpoints

- POST /api/v1/ai/chat
- POST /api/v1/ai/chat/stream

## Public endpoints

- GET /health
- GET /ready
- GET /api/v1/system/info

## Security reminder

Never place backend secrets or JWT secrets in Vite environment variables.
