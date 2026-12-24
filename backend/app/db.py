from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session


def make_engine(database_url: str) -> Engine:
    # pool_pre_ping replaces connections that died, for example after a database restart.
    return create_engine(database_url, pool_pre_ping=True)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """Save every change made in the block, or none of them if it fails."""
    with Session(engine) as session, session.begin():
        yield session
