# --- Stage 1: builder ---
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

# Kopiujemy pyproject.toml oraz uv.lock (gwiazdka * sprawia, że brak uv.lock nie przerwie buildu)
COPY pyproject.toml uv.lock* ./

# Instalujemy zależności (bez samego projektu i bez zależności dev)
RUN uv sync --no-dev --no-install-project

# --- Stage 2: runtime ---
FROM python:3.12-slim-bookworm

WORKDIR /app

# Tworzymy dedykowanego użytkownika (bezpieczeństwo - nie działamy jako root)
RUN useradd -m -u 1000 appuser

# Kopiujemy gotowe środowisko wirtualne z etapu builder
COPY --from=builder /app/.venv /app/.venv

# Kopiujemy kod aplikacji
COPY ./app /app/app

# Ustawiamy ścieżkę do binarek w .venv
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
