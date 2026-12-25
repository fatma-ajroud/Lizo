"""What the routes need: a database session and a place for files."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db import session_scope
from app.invoices.storage import Storage


def get_session(request: Request) -> Iterator[Session]:
    with session_scope(request.state.engine) as session:
        yield session


def get_storage(request: Request) -> Storage:
    storage: Storage = request.state.storage
    return storage


# scope="function" saves before the answer leaves, so "201 Created" is never a false promise.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]
StorageDep = Annotated[Storage, Depends(get_storage)]
