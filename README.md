# Lizo

Lizo reads English and French invoices and shows where every value came from.

> Early development: only the first building blocks are here.

## Run the backend

You need [uv](https://docs.astral.sh/uv/), which also installs Python for you.

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000/api/health>.

## Run the tests

```bash
cd backend
uv run pytest
```

## Check the code

```bash
cd backend
uv run ruff format
uv run ruff check
uv run mypy
```
