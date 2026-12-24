from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import Engine, make_url

from app.config import Settings
from app.db import make_engine


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Connect to a separate, empty database, so tests never touch your own invoices."""
    url = make_url(Settings().database_url.get_secret_value())
    test_url = url.set(database=f"{url.database}_test")
    name = sql.Identifier(str(test_url.database))

    server = url.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(server, autocommit=True, connect_timeout=5) as connection:
        connection.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        connection.execute(sql.SQL("CREATE DATABASE {}").format(name))

    test_engine = make_engine(test_url.render_as_string(hide_password=False))
    yield test_engine
    test_engine.dispose()
