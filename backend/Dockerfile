FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./

FROM base AS development
RUN uv sync --frozen --no-install-project
COPY . .
RUN uv sync --frozen && mkdir -p /app/staticfiles
CMD ["sh", "/app/entrypoint.sh"]

FROM base AS production
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev && python manage.py collectstatic --noinput
USER 65534:65534
CMD ["sh", "/app/entrypoint.sh"]

