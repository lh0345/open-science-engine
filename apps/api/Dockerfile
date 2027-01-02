FROM ghcr.io/astral-sh/uv:0.14.0 AS uv
FROM python:3.14.11-slim-bookworm AS runtime

COPY --from=uv /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy

WORKDIR /app

COPY apps/api/pyproject.toml apps/api/uv.lock ./
COPY apps/api/alembic.ini ./
COPY apps/api/migrations ./migrations
COPY apps/api/src ./src

RUN uv sync --frozen --no-dev

ENV PATH="/opt/venv/bin:${PATH}"

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn open_science_api.main:app --host 0.0.0.0 --port 8000"]
