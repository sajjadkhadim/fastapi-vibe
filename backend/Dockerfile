FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock ./
COPY README.md /README.md
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/src ./src

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "fastapi_vibe.app:app", "--host", "0.0.0.0", "--port", "8000"]
