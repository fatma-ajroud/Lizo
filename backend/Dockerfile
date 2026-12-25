FROM python:3.12-slim

COPY --from=astral/uv:0.14.0 /uv /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

# The libraries come first: Docker reuses this layer until the lock file changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

# Run as an ordinary user, so a break-in would not get administrator rights.
# /data holds the uploaded files, and this user must be allowed to write there.
RUN useradd --system lizo && mkdir /data && chown lizo /data
USER lizo

ENV PATH="/app/.venv/bin:$PATH"
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
