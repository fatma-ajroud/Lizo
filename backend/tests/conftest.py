from collections.abc import Iterator

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import Engine, make_url
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Create a separate, empty database, so tests never touch your own invoices."""
    url = make_url(Settings().database_url.get_secret_value())
    test_url = url.set(database=f"{url.database}_test")
    name = sql.Identifier(str(test_url.database))

    server = url.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(server, autocommit=True, connect_timeout=5) as connection:
        connection.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        connection.execute(sql.SQL("CREATE DATABASE {}").format(name))

    return test_url.render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def alembic_config(test_database_url: str) -> Config:
    config = Config("alembic.ini")
    config.attributes["database_url"] = test_database_url
    return config


@pytest.fixture(scope="session")
def engine(test_database_url: str, alembic_config: Config) -> Iterator[Engine]:
    """Connect to the test database, with every table created by the migrations."""
    command.upgrade(alembic_config, "head")
    test_engine = make_engine(test_database_url)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Give the test a session, then undo everything it changed."""
    with Session(engine) as test_session:
        yield test_session
        test_session.rollback()
