# FastAPI Vibe — CLI Command Reference

This project is a FastAPI backend + Vue frontend monorepo. The commands below are restricted to tools that are actually relevant to this repository, the files in it, and the commands used during the project workflow.

## 1. Project CLI Philosophy

This repo uses a small, practical command set:

- Python 3.12 for the backend
- uv for dependency management and test execution
- pytest for backend tests
- Uvicorn for local FastAPI startup
- npm for the frontend
- Vite for frontend dev/build workflow
- Docker Compose for stack startup and validation
- Git for repository-state checking and change review

The guiding idea is:

- run backend commands from backend/
- run frontend commands from frontend/
- run Docker commands from the repository root
- verify with the minimal relevant command
- avoid destructive commands unless clearly required

## 2. Directory Context

Project root:

- `backend/` — FastAPI app, tests, and Python dependencies
- `frontend/` — Vue 3 + TypeScript app
- `docs/` — project documentation
- `postman/` — API collections and environments
- `README.md` — user-facing project instructions
- `docker-compose.yml` — root Docker Compose stack definition
- `.env.example` — root-level example env file

Relevant backend entrypoints:

- `backend/src/fastapi_vibe/app.py`
- `backend/src/fastapi_vibe/api/v1/router.py`
- `backend/src/fastapi_vibe/api/v1/health.py`
- `backend/src/fastapi_vibe/api/v1/system.py`
- `backend/src/fastapi_vibe/api/v1/auth.py`
- `backend/src/fastapi_vibe/api/v1/ai.py`

Relevant frontend entrypoints:

- `frontend/package.json`
- `frontend/vite.config.ts`
- `frontend/src/`
- `frontend/Dockerfile`
- `frontend/nginx.conf`

Docker files:

- `docker-compose.yml`
- `backend/Dockerfile`
- `frontend/Dockerfile`
- `backend/.dockerignore`
- `frontend/.dockerignore`

## 3. PowerShell

These commands are useful in the Windows/PowerShell workflow used for this project.

### `Set-Location`

Purpose: move to a project directory.

Why in this project: all backend, frontend, and Docker commands are run from the correct working directory.

Example:

```powershell
Set-Location D:\Projects\Training\fastapi-vibe\backend
Set-Location D:\Projects\Training\fastapi-vibe\frontend
Set-Location D:\Projects\Training\fastapi-vibe
```

Expected result: the shell is positioned in the target folder.

### `Get-Location`

Purpose: print the current working directory.

Example:

```powershell
Get-Location
```

Expected result: a path like `D:\Projects\Training\fastapi-vibe\backend`.

### `Get-ChildItem`

Purpose: list files and folders.

Why in this project: used to inspect repository layout without modifying anything.

Example:

```powershell
Get-ChildItem
Get-ChildItem backend
Get-ChildItem frontend
```

Expected result: directory listings for the repository or subfolders.

### `Test-Path`

Purpose: check whether a file or folder exists.

Example:

```powershell
Test-Path backend\pyproject.toml
Test-Path frontend\package.json
```

Expected result: `True` or `False`.

### `Get-Content`

Purpose: read a file.

Example:

```powershell
Get-Content README.md
Get-Content backend\.env.example
```

Expected result: file contents printed to the terminal.

### `Select-String`

Purpose: search text within files.

Example:

```powershell
Select-String -Path . -Pattern "uvicorn|pytest|docker compose"
```

Expected result: matching lines from files.

### `Invoke-WebRequest`

Purpose: issue HTTP requests from PowerShell.

Why this is relevant here: the project was validated with PowerShell HTTP checks while Docker was running, especially for `http://localhost:8000/api/v1/health` and `http://localhost:8080`.

Example:

```powershell
Invoke-WebRequest -Uri http://localhost:8000/api/v1/health -UseBasicParsing
```

Expected result: JSON health response.

Important note: `curl` in PowerShell often resolves to the alias for `Invoke-WebRequest`, so the project’s Windows terminal behavior is best documented with `Invoke-WebRequest` for clarity.

## 4. Python

Python is the backend runtime and the repo explicitly targets Python 3.12.

### `python --version`

Purpose: print the active Python version.

Why this project uses it: the repo requires Python 3.12 and the backend `pyproject.toml` includes `requires-python = ">=3.12,<3.13"`.

Example:

```powershell
python --version
```

Expected result: a Python 3.12.x version string.

Common mistake:

- using a Python version outside the project range
- using a globally installed Python instead of the uv-managed environment

### `python -m pytest`

Purpose: run the backend test suite using Python’s module mode.

Why it is preferred here: this is explicit, reliable in a virtual environment, and avoids ambiguity about which installed pytest is being run.

Example:

```bash
python -m pytest -v
```

Expected result: tests run via the active interpreter.

Why this is often preferable to `pytest`:

- it guarantees the same interpreter is used
- it avoids accidentally invoking a different global installation
- it is more reliable inside a project virtual environment

### `python -m uvicorn`

Purpose: start Uvicorn as a Python module.

Example:

```bash
python -m uvicorn fastapi_vibe.app:app --reload --host 127.0.0.1 --port 8000
```

Why it matters: this is the underlying Python module invocation behind the `uv run uvicorn ...` workflow, but the repo prefers `uv run` so the environment and dependencies are managed consistently.

## 5. uv

The project explicitly uses `uv` for dependency and environment management.

### `uv sync`

Purpose: install dependencies from the lock file into the project environment.

Why this project uses it: `backend/pyproject.toml` and `backend/uv.lock` are the source of truth for backend dependencies.

Where to run it: from `backend/`.

Example:

```bash
cd backend
uv sync
```

Expected result: the backend environment is created or updated to match the locked dependency set.

When not to use it: not needed if the environment already matches the lock file and you are only reading code or checking git status.

### `uv lock`

Purpose: regenerate the lock file based on dependency declarations.

Why this project uses it: the repo includes `uv.lock`, and the AGENTS instructions explicitly say not to manually edit it.

Where to run it: from `backend/`.

Example:

```bash
cd backend
uv lock
```

Expected result: lock file updated to reflect current dependency resolution.

When not to use it: do not run it casually during a documentation-only task; it is a dependency update action, not a routine application command.

### `uv run`

Purpose: run a command inside the project-managed environment.

Why this project uses it: the repo’s normal workflow is `uv run python -m pytest` and `uv run uvicorn ...`.

Example:

```bash
cd backend
uv run python -m pytest -v
uv run uvicorn fastapi_vibe.app:app --reload
```

Expected result: the command runs with the environment created and locked by uv.

### `uv run python`

Purpose: execute Python through the uv-managed environment.

Example:

```bash
cd backend
uv run python --version
uv run python -m pytest -v
```

Why this project uses it: it ensures pytest is executed with the repo’s intended Python version and installed dependencies.

### `uv run python -m pytest`

Purpose: run the backend suite via the uv environment.

This is the project’s authoritative backend test command:

```bash
cd backend
uv run python -m pytest -v
```

Comparison with `pytest`:

- `uv run python -m pytest` runs pytest through the project environment
- `pytest` may resolve to a different installed copy on the machine
- in this repo, the uv-managed environment is the intended one

### `uv run uvicorn ...`

Purpose: start the FastAPI app using the repo’s Python environment and dependency set.

Example:

```bash
cd backend
uv run uvicorn fastapi_vibe.app:app --reload
```

Why this matters: this is the project’s local development startup path.

The application import path is the actual package entrypoint:

- `fastapi_vibe.app:app`

That means:

- module: `fastapi_vibe.app`
- object: `app`

The actual app object is created in `backend/src/fastapi_vibe/app.py` and then assigned to `app = create_app()`.

### `uv pip`

Purpose: install or manage pip packages within a uv-managed environment.

Why this project uses it: sometimes useful for environment repair or environment-level inspection, but not the repo’s standard workflow.

Example:

```bash
cd backend
uv pip list
```

Expected result: installed package list for the uv environment.

When not to use it: avoid using it as a replacement for `uv sync` in normal project work.

### `uv python`

Purpose: inspect or manage Python interpreters used by uv.

Example:

```bash
uv python find
```

Why it matters: helps find the correct interpreter when working with Python 3.12.

### `uv venv`

Purpose: create a virtual environment manually.

Example:

```bash
cd backend
uv venv
```

Expected result: a `.venv` directory is created.

When not to use it: the repo already uses the standard uv workflow and does not depend on manually creating a virtualenv in normal development.

### `uv init`

Purpose: initialize a new project.

Why this repo does not use it here: the repo already exists and is not a new uv project from scratch.

### `uv add`

Purpose: add dependencies to a project.

Why this repo does not use it as a day-to-day workflow: dependencies are already declared in `backend/pyproject.toml` and locked in `backend/uv.lock`.

### `uv add --dev`

Purpose: add development-only dependencies.

Why this repo uses the `dependency-groups` section instead: `backend/pyproject.toml` already contains a `dev` group with `pytest`.

### `uv remove`

Purpose: remove dependencies.

Why not used here: dependency changes were not part of the project’s documentation workflow.

## 6. FastAPI / Uvicorn

The backend application entrypoint is:

```bash
fastapi_vibe.app:app
```

This comes from:

- package: `fastapi_vibe`
- module: `app`
- object: `app`

The actual startup command used by the repo is:

```bash
cd backend
uv run uvicorn fastapi_vibe.app:app --reload
```

### Command breakdown

`uv`
- runs the command inside the uv-managed environment

`run`
- tells uv to execute a command in the project environment

`uvicorn`
- the ASGI server used to boot the FastAPI application

`fastapi_vibe.app`
- the Python module path

`:app`
- the FastAPI application instance to serve

`--reload`
- watch the source tree and restart the server when files change

Why this matters in this project:

- the app uses API versioning under `/api/v1`
- the main router is mounted in `backend/src/fastapi_vibe/api/v1/router.py`
- the app includes health, auth, system, and AI endpoints

### Development mode

```bash
cd backend
uv run uvicorn fastapi_vibe.app:app --reload
```

Expected result:

- the app starts on port 8000 in dev mode
- code changes reload automatically

### Host and port

The project uses the default local FastAPI port 8000.

Examples:

```bash
uv run uvicorn fastapi_vibe.app:app --host 127.0.0.1 --port 8000
uv run uvicorn fastapi_vibe.app:app --host 0.0.0.0 --port 8000
```

When to use each:

- `127.0.0.1` — loopback only; useful for local-only access on the same machine
- `localhost` — also loopback; usually equivalent to `127.0.0.1`
- `0.0.0.0` — binds to all interfaces; required inside Docker so container traffic can reach the app

Why `0.0.0.0` matters in Docker:

- the host machine accesses the container via mapped ports
- containers do not use your local machine’s loopback logic the same way host processes do
- binding to `0.0.0.0` makes the app reachable from container networking and port forwarding

### Local backend URL

The project’s documentation indicates:

- local backend: `http://localhost:8000`
- health endpoint: `http://localhost:8000/api/v1/health`
- ready endpoint: `http://localhost:8000/api/v1/ready`

## 7. pytest

The backend tests live in `backend/tests/` and the repo explicitly uses pytest.

### Core project test command

```bash
cd backend
uv run python -m pytest -v
```

This is the main suite run for the project.

### Useful project-specific examples

```bash
cd backend
uv run python -m pytest -q
uv run python -m pytest tests/test_ai_chat.py -v
uv run python -m pytest tests/test_health.py -v
uv run python -m pytest tests/test_system.py -v
```

### Options relevant to this project

#### `-v` (verbose)

Purpose: print each test name and result, making it easier to follow the suite during lessons and debugging.

#### `-q` (quiet)

Purpose: less output; useful for quick checks when the suite is known to be stable.

#### `-k`

Purpose: run only tests whose names match a keyword.

Example:

```bash
cd backend
uv run python -m pytest -k auth -v
```

#### `-x`

Purpose: stop immediately after the first failure.

Example:

```bash
cd backend
uv run python -m pytest -x -v
```

#### `--tb`

Purpose: control traceback formatting.

Example:

```bash
cd backend
uv run python -m pytest --tb=short -v
```

#### `-s`

Purpose: show stdout/stderr from tests.

Example:

```bash
cd backend
uv run python -m pytest -s tests/test_ai_chat.py -v
```

### Why the project emphasizes `uv run python -m pytest -v`

This project’s AGENTS instructions explicitly say:

```bash
uv run python -m pytest -v
```

This is intentionally more robust than a direct `pytest` invocation because it ensures:

- the repo’s selected Python interpreter is in use
- the uv-managed environment is active
- the right dependency set is used

### Test files that actually exist in this repo

- `backend/tests/test_ai_chat.py`
- `backend/tests/test_auth.py`
- `backend/tests/test_errors.py`
- `backend/tests/test_health.py`
- `backend/tests/test_system.py`

### How the test suite was used during lessons

The suite was used as a verification tool for:

- auth behavior
- AI chat behavior and error mapping
- health and system endpoints
- request ID/error handling
- configuration/environment validation

This is a backend verification workflow, not a generic application runner.

## 8. Node.js / npm

The frontend uses Node.js and npm, as defined in `frontend/package.json`.

### `node --version`

Purpose: show the installed Node.js version.

Example:

```bash
node --version
```

Expected result: a Node.js version such as `v20.x`.

### `npm --version`

Purpose: show the installed npm version.

Example:

```bash
npm --version
```

Expected result: an npm version string.

### `npm install`

Purpose: install frontend dependencies from `package.json` and generate the lock state.

Where to run it: from `frontend/`.

Example:

```bash
cd frontend
npm install
```

Expected result: `node_modules` is created and `package-lock.json` is used for the project’s dependency state.

### `npm ci`

Purpose: install dependencies exactly from the lock file; this is meant for CI and reproducible installs.

Why this matters in Docker: the frontend `Dockerfile` uses `npm ci` to produce a clean install from the locked dependency tree.

Example:

```bash
cd frontend
npm ci
```

Expected result: dependencies installed in a deterministic way from lock contents.

Difference between `npm install` and `npm ci`:

- `npm install` — updates or resolves dependencies and can change lock state
- `npm ci` — strict, reproducible install using the lock file, ideal for build pipelines and Docker images

### `npm run dev`

Purpose: start the Vue/Vite development server.

Project example:

```bash
cd frontend
npm run dev
```

This uses the `dev` script in `frontend/package.json`:

```json
"dev": "vite --host 0.0.0.0 --port 5173"
```

Expected result: the frontend dev server serves the app at:

- `http://localhost:5173`

Why this matters: the frontend is a Vite app and binds to `0.0.0.0` for container and local network compatibility.

### `npm run lint`

Purpose: run ESLint for frontend code quality checks.

Example:

```bash
cd frontend
npm run lint
```

Expected result: lint warnings/errors are printed, but the command does not build the app.

### `npm run build`

Purpose: build the production frontend bundle.

Project example:

```bash
cd frontend
npm run build
```

This calls:

```json
"build": "vue-tsc --noEmit && vite build"
```

Expected result: `dist/` is generated with the production bundle.

Why this matters: the Docker frontend image builds the app with `npm run build` before serving it from nginx.

### `npm run preview`

Purpose: serve the built production bundle locally for a final preview check.

Project example:

```bash
cd frontend
npm run preview
```

This uses:

```json
"preview": "vite preview --host 0.0.0.0 --port 4173"
```

Expected result: the built app is served on port 4173.

## 9. Vue / Vite

This frontend uses Vue 3 and Vite, not a Vue CLI workflow.

The project’s `package.json` scripts reflect the Vite-based flow:

- `npm run dev` -> local development
- `npm run build` -> production bundle build
- `npm run preview` -> preview the production bundle

`vite.config.ts` confirms the frontend configuration:

```ts
server: {
  host: '0.0.0.0',
  port: 5173,
},
preview: {
  host: '0.0.0.0',
  port: 4173,
},
```

What Vite is doing in this repo:

- serves the app in development mode
- transpiles TypeScript/Vue sources
- bundles the production app for deployment
- works with `npm run build` and `npm run preview`

This repo does not use `vue-cli-service` commands.

## 10. Docker

The project uses Docker and Docker Compose. The commands below are the ones relevant to this repo.

### `docker --version`

Purpose: confirm the Docker CLI is installed.

Example:

```bash
docker --version
```

Expected result: a Docker version string.

### `docker compose version`

Purpose: confirm the Docker Compose plugin is available.

Example:

```bash
docker compose version
```

Expected result: Compose version information.

## 11. Docker Compose

Run these commands from the repository root, not from inside backend or frontend directories.

### `docker compose config`

Purpose: validate the Compose file and print the resolved service configuration.

Project example:

```bash
cd D:\Projects\Training\fastapi-vibe
docker compose config
```

Expected result: service configuration for backend, frontend, networks, and volumes is rendered without starting containers.

### `docker compose build`

Purpose: build the Docker images for the project.

Project example:

```bash
cd D:\Projects\Training\fastapi-vibe
docker compose build
```

Expected result: backend and frontend images are built from:

- `backend/Dockerfile`
- `frontend/Dockerfile`

### `docker compose build --no-cache`

Purpose: rebuild images without reusing cached layers.

When to use it:

- after changing base images or dependency install logic
- when troubleshooting stale build behavior

Why not to use it routinely:

- it is slower
- it wastes time for normal edits
- the project’s normal workflow relies on cached layers for speed

### `docker compose up`

Purpose: create or start containers according to the Compose file.

This command will generally recreate containers if needed and attach to logs in the foreground.

### `docker compose up -d`

Purpose: create/start containers in detached mode.

Project example:

```bash
cd D:\Projects\Training\fastapi-vibe
docker compose up -d
```

Expected result:

- backend container runs on port 8000
- frontend container runs on port 8080
- stack continues running in the background

Difference between `up` and `up -d`:

- `docker compose up` — foreground, interactive logs
- `docker compose up -d` — background mode, quieter and preferred for normal project startup

### `docker compose down`

Purpose: stop and remove the containers defined by Compose.

Important:

- this stops the app stack
- it removes the network and containers created by Compose
- it does not necessarily remove named volumes unless the Compose file configuration or the `-v` flag is used

Example:

```bash
docker compose down
```

### `docker compose stop`

Purpose: stop containers without removing them.

Difference from `down`:

- `stop` keeps the containers, just stops them
- `down` removes the containers and network

### `docker compose start`

Purpose: start previously stopped containers without rebuilding them.

### `docker compose restart`

Purpose: restart containers without going through a full rebuild or recreate cycle.

### `docker compose ps`

Purpose: show container status and ports.

Example:

```bash
docker compose ps
```

Expected result: a table showing which containers are running and their mapped ports.

### `docker compose logs`

Purpose: inspect container logs.

Example:

```bash
docker compose logs backend
docker compose logs frontend
```

Expected result: recent application logging from the chosen service.

### `docker compose logs -f`

Purpose: follow log output in real time.

Example:

```bash
docker compose logs -f backend
```

Expected result: continuous log output until interrupted.

### `docker compose logs -f backend`

Purpose: view only backend logs while the app is running.

Why it is useful here: the backend had startup issues that were diagnosed through the logs, including database path and startup failures.

## 12. Docker Debugging

These commands are the most useful for this repository when a container fails to start or the app is not responding.

### Check container status

```bash
docker compose ps
```

Purpose: confirm each service is running or unhealthy.

### Read backend logs

```bash
docker compose logs backend
```

Purpose: inspect startup and runtime failures.

### Follow logs in real time

```bash
docker compose logs -f backend
```

Purpose: watch the backend during startup or debugging.

### Inspect frontend logs

```bash
docker compose logs frontend
```

Purpose: look for static site or nginx-related issues.

### Exec into a running container

```bash
docker compose exec backend sh
```

or

```bash
docker compose exec frontend sh
```

Purpose: inspect files and environment inside a live container.

This is useful for checking:

- whether the app started
- whether environment variables are present
- whether `/data` exists for SQLite persistence
- whether the app is listening on the expected port

For this repo, the most relevant debugging path was:

1. `docker compose ps`
2. `docker compose logs backend`
3. inspect environment and container startup behavior

## 13. Git

Git is used for repository status checks and change review.

### `git status`

Purpose: show current repository state.

Why this project uses it: AGENTS instructions explicitly say to check git status before significant work and after implementation.

Example:

```bash
git status --short
```

Expected result: modified and untracked files are listed.

### `git diff`

Purpose: show the exact content changes between working tree and committed state.

Why this project uses it: it helps verify that Copilot changes remain scoped and do not unintentionally alter unrelated files.

Example:

```bash
git diff
```

Expected result: patch content for the current workspace.

### `git diff --stat`

Purpose: summarize the change footprint without large patch output.

Why this is useful: it quickly shows whether a session changed more than expected and helps keep work constrained.

Example:

```bash
git diff --stat
```

Expected result: a compact file-by-file summary.

### `git add`

Purpose: stage changes for commit.

Example:

```bash
git add README.md
git add docs/cli-command-reference.md
```

### `git commit`

Purpose: create a commit with a message.

Example:

```bash
git commit -m "Lesson 21 - Frontend Architecture & API Layer Cleanup"
```

This appears in the project history and is a normal repository command used during the project.

### `git log`

Purpose: view recent history.

Example:

```bash
git log --oneline -n 10
```

### `git branch`

Purpose: show current branch and branch list.

### `git checkout`

Purpose: move to another branch or restore files as appropriate.

### `git switch`

Purpose: modern alternative to `git checkout` for branch moves.

These are generally relevant, but the repo’s actual workflow emphasized `status`, `diff`, and targeted verification rather than branch-heavy operations.

## 14. Environment Variables

The project uses environment variables for config and secrets. They are documented in:

- `.env.example`
- `backend/.env.example`
- `frontend/.env.example`
- `docker-compose.yml`

Project variables that actually exist:

- `ENVIRONMENT`
- `LOG_LEVEL`
- `LLM_PROVIDER`
- `LLM_MODEL`
- `LLM_API_BASE_URL`
- `LLM_TIMEOUT_SECONDS`
- `LLM_MAX_RETRIES`
- `DATABASE_URL`
- `DATABASE_ECHO`
- `AUTH_USERNAME`
- `AUTH_PASSWORD`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`
- `VITE_API_BASE_URL`

Important rules from the repo:

- do not commit real secrets
- `.env` files are ignored by `.gitignore`
- `.env.example` is the shared template file
- Docker Compose injects environment values directly

Example from the repo:

```bash
DATABASE_URL=sqlite+aiosqlite:////data/fastapi_vibe.db
JWT_SECRET_KEY=change-me-in-development-use-a-real-secret
VITE_API_BASE_URL=http://localhost:8000
```

Do not expose actual secret values in docs or example output.

## 15. API Testing

The project includes manual API testing via Postman under `postman/`, and the backend exposes the following API routes.

### Health endpoint

```bash
GET /api/v1/health
```

Example:

```bash
curl http://localhost:8000/api/v1/health
```

or in PowerShell:

```powershell
Invoke-WebRequest -Uri http://localhost:8000/api/v1/health -UseBasicParsing
```

Expected result:

```json
{"status":"healthy"}
```

### Readiness endpoint

```bash
GET /api/v1/ready
```

Example:

```bash
curl http://localhost:8000/api/v1/ready
```

Expected result: status may be `ready` or `unavailable`, depending on Ollama.

### System info

```bash
GET /api/v1/system/info
```

Example:

```bash
curl http://localhost:8000/api/v1/system/info
```

### Auth token endpoint

```bash
POST /api/v1/auth/token
```

Example request body:

```json
{
  "username": "admin",
  "password": "replace-me"
}
```

Expected result: returns a JWT token with `token_type: "bearer"`.

### AI chat endpoint

```bash
POST /api/v1/ai/chat
```

Example request body:

```json
{
  "message": "Hello from the CLI"
}
```

The route is authenticated and expects a bearer token.

### Streaming AI chat endpoint

```bash
POST /api/v1/ai/chat/stream
```

This returns newline-delimited JSON (`application/x-ndjson`) and is a streaming endpoint.

Bearer token pattern:

```bash
curl -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello"}' \
  http://localhost:8000/api/v1/ai/chat
```

PowerShell equivalent:

```powershell
$token = "<TOKEN>"
Invoke-WebRequest -Method Post -Uri http://localhost:8000/api/v1/ai/chat -Headers @{ Authorization = "Bearer $token" } -ContentType "application/json" -Body '{"message":"Hello"}'
```

### Postman vs CLI

The repo has a `postman/` directory for manual request testing. That is the project’s structured API-testing workflow. CLI examples are good for learning and quick checks, but the repo itself organizes manual testing around Postman collections and environments.

## 16. Daily Development Workflow

This is the realistic workflow for the project as it exists today.

### Start the backend locally

```bash
cd backend
uv sync
uv run uvicorn fastapi_vibe.app:app --reload
```

Expected result: FastAPI app starts and serves the API on `http://localhost:8000`.

### Run all backend tests

```bash
cd backend
uv run python -m pytest -v
```

### Run one test file

```bash
cd backend
uv run python -m pytest tests/test_health.py -v
uv run python -m pytest tests/test_ai_chat.py -v
uv run python -m pytest tests/test_system.py -v
```

### Run one test

```bash
cd backend
uv run python -m pytest tests/test_health.py -v -k health
```

### Start the frontend locally

```bash
cd frontend
npm install
npm run dev
```

Expected result: Vite dev server runs at `http://localhost:5173`.

### Verify the frontend

```bash
cd frontend
npm run lint
npm run build
```

### Docker validation workflow

From the repo root:

```bash
docker compose config
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f
docker compose down
```

## 17. Command Decision Guide

| Situation | Command |
|---|---|
| Start backend locally | `cd backend && uv run uvicorn fastapi_vibe.app:app --reload` |
| Run all backend tests | `cd backend && uv run python -m pytest -v` |
| Run one test file | `cd backend && uv run python -m pytest tests/test_health.py -v` |
| Run one test | `cd backend && uv run python -m pytest tests/test_health.py -k health -v` |
| Start Vue dev server | `cd frontend && npm run dev` |
| Check frontend lint | `cd frontend && npm run lint` |
| Build frontend | `cd frontend && npm run build` |
| Validate Docker Compose | `docker compose config` |
| Build Docker images | `docker compose build` |
| Start containers | `docker compose up -d` |
| Stop containers | `docker compose down` |
| View container logs | `docker compose logs -f backend` |
| Check Git changes | `git status --short` |

## 18. Common Project Mistakes

These are mistakes specifically relevant to this repository and the current workflow:

- running backend commands from the repo root instead of `backend/`
- running frontend commands from the repo root instead of `frontend/`
- using a Python version other than 3.12
- invoking `pytest` without `uv run` in a uv-managed environment
- using the wrong FastAPI module path, such as a non-existent import instead of `fastapi_vibe.app:app`
- forgetting `0.0.0.0` inside Docker startup commands
- using `localhost:8000` in browser code when the frontend is served through Docker and the API base URL must be configured correctly
- running Docker from the wrong directory; Compose is intended to run from the repo root
- confusing `docker compose stop` with `docker compose down`
- confusing `npm install` with `npm ci`; the latter is the Docker-friendly locked install
- checking only code but not `git diff` before finishing work

## 19. Command Anatomy

### `uv run python -m pytest -v`

- `uv` — use the uv-managed environment
- `run` — execute within the project environment
- `python` — invoke Python
- `-m` — run a module
- `pytest` — the Python test runner
- `-v` — verbose output

### `uv run uvicorn fastapi_vibe.app:app --reload`

- `uv` — use uv environment
- `run` — run in that environment
- `uvicorn` — ASGI server
- `fastapi_vibe.app` — module path
- `:app` — FastAPI app object
- `--reload` — restart on file changes

### `docker compose up -d`

- `docker` — Docker CLI
- `compose` — Compose subcommand
- `up` — create/start services
- `-d` — detached mode

### `npm run build`

- `npm` — Node package manager
- `run` — execute a script from `package.json`
- `build` — script name defined in the app package

## 20. Safe vs Dangerous Commands

### Safe commands

These are normal verification and development commands:

- `git status`
- `git diff`
- `git diff --stat`
- `uv sync`
- `uv run python -m pytest -v`
- `uv run uvicorn fastapi_vibe.app:app --reload`
- `npm run lint`
- `npm run build`
- `docker compose config`
- `docker compose ps`
- `docker compose logs`

### Caution commands

These are valid but should be used intentionally:

- `uv lock`
- `uv add ...`
- `uv remove ...`
- `npm install`
- `npm ci`
- `docker compose build`
- `docker compose up -d`
- `docker compose restart`
- `docker compose down`

### Dangerous commands

These should not be used in this repo unless explicitly justified and reviewed:

- `git reset --hard`
- `git clean -fd`
- `git push --force`
- deleting Docker volumes by name (`docker volume rm ...`)
- deleting Docker images by name (`docker rmi ...`)
- destructive file removal in project directories

These commands are unsafe because they can remove local work, generated state, or project data without a clear recovery path.

## 21. Quick Reference Cheat Sheet

### Backend

```bash
cd backend
uv sync
uv run python -m pytest -v
uv run uvicorn fastapi_vibe.app:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
npm run lint
npm run build
```

### Docker

```bash
cd D:\Projects\Training\fastapi-vibe
docker compose config
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f backend
docker compose down
```

### Git

```bash
git status --short
git diff --stat
```

## 22. Project-Specific Notes

- This repo is a Python 3.12 backend with a Vue 3 frontend.
- Dependencies are managed by uv in `backend/`.
- Frontend dependencies are managed by npm in `frontend/`.
- Docker Compose commands are run at the repository root.
- Local backend health and readiness are exposed under `/api/v1`.
- The repository intentionally distinguishes between local development commands and Docker-aware runtime configuration.
- PowerShell usage on Windows is real, and the app was validated with PowerShell commands such as `Invoke-WebRequest` because `curl` semantics differ in Windows shells.

## 23. Summary

The commands that actually matter for this project are the ones that support the repository’s current workflow:

- `uv sync`, `uv run python -m pytest -v`, `uv run uvicorn fastapi_vibe.app:app --reload`
- `npm install`, `npm run dev`, `npm run lint`, `npm run build`
- `docker compose config`, `docker compose build`, `docker compose up -d`, `docker compose ps`, `docker compose logs -f`, `docker compose down`
- `git status`, `git diff`, `git diff --stat`

Everything else in this guide is included only as a contextual explanation or a repository-appropriate alternative, not as an invented workflow.
