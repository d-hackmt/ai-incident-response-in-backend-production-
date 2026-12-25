# One image for the AI side: the agent (website + brain) and its toolbox (MCP server).
# Cloud Run tells the container which port to use in $PORT (usually 8080).
#   agent -> the default command below
#   mcp   -> deployed with command "python -m mcp_server.server"
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /usr/local/bin/uv
WORKDIR /srv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PORT=8080

# Install libraries first: this layer is reused until uv.lock changes (faster builds)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY mcp_server ./mcp_server

RUN useradd --create-home appuser
USER appuser
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
