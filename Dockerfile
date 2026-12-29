# --- Stage 1: builder ---
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# --- Stage 2: runtime ---
FROM python:3.12-slim-bookworm
WORKDIR /app

# Nie uruchamiamy FastAPI jako root
RUN useradd -m -u 1000 appuser
COPY --from=builder /app/.venv /app/.venv
COPY ./app /app/app

ENV PATH="/app/.venv/bin:$PATH"
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
