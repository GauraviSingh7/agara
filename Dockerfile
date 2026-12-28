# The whole app in one image: the web pages, and the server that also serves them.
#
#   docker build -t agara .
#   docker run --rm -p 8000:8000 --env-file .env agara     (see docs/deploy.md)

FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
# npm says nothing when an optional part fails to download, and Vite can't run without one of them.
RUN npm ci && node -e "import('rolldown')"
COPY frontend/ ./
# A public address never shows invented updates, books or memories. A build shows none unless told to, and this
# says so as well. See frontend/src/features/home/samples.ts.
ENV VITE_SHOW_SAMPLES=false
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.14 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache
COPY backend/app ./app
COPY backend/db/migrations ./db/migrations
COPY --from=web /app/frontend/dist /app/frontend/dist

# Nothing in the app needs to be written to, so it runs as someone who can't.
RUN useradd --system --no-create-home agara
USER agara
ENV PATH="/app/backend/.venv/bin:$PATH" APP_ENV=production
EXPOSE 8000
# One worker: reminders and nudges run inside the app, and two would each send their own.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
