from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from app.api import invoices
from app.api.errors import answer_rejected_file
from app.config import Settings
from app.db import make_engine
from app.extraction.intake import RejectedFile
from app.invoices.storage import local_storage


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[dict[str, Any]]:
        """Open what every request shares when the app starts, and close it at the end."""
        used = settings or Settings()
        engine = make_engine(used.database_url.get_secret_value())
        yield {"engine": engine, "storage": local_storage(used.storage_dir)}
        engine.dispose()

    app = FastAPI(title="Lizo", lifespan=lifespan)
    app.add_exception_handler(RejectedFile, answer_rejected_file)
    app.include_router(invoices.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
