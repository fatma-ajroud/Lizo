![Lizo reads English and French invoices and shows where every value came from](docs/brand/banner.svg)

# Lizo

[![Checks](https://github.com/fatma-ajroud/Lizo/actions/workflows/ci.yml/badge.svg)](https://github.com/fatma-ajroud/Lizo/actions/workflows/ci.yml)

Lizo reads English and French invoices and shows where every value came from.

> Early development: only the first building blocks are here.

## Start Lizo

You need [Docker](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up -d --build --wait
```

Then open <http://localhost:8080>. To stop it, run `docker compose stop`.

The next two sections are for changing the code: they restart by themselves when you save a file.

## Run the backend

You need [uv](https://docs.astral.sh/uv/), which also installs Python for you, and Docker for the
database.

```bash
docker compose up -d --wait db
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000/docs>. This page lists every address of the API and lets you try them,
for example to upload a PDF invoice.

## Run the web app

You need [Node.js](https://nodejs.org/) 24 or newer. Start the backend first, because the web app sends
your invoices to it.

```bash
cd web
npm ci
npm run dev
```

Then open <http://localhost:5173>.

## Run the tests

The backend tests need the database and the `.env` file from "Run the backend".

```bash
cd backend
uv run pytest

cd ../web
npm test
```

## Measure accuracy

Lizo is tested on 120 invoices with known answers. See [how accuracy is measured](backend/evaluation/README.md).

## Check the code

```bash
cd backend
uv run ruff format
uv run ruff check
uv run mypy

cd ../web
npm run typecheck
```
