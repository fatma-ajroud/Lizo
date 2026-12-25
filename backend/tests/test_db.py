from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.db import session_scope


@pytest.fixture
def notes(engine: Engine) -> Iterator[None]:
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE notes (body text NOT NULL)"))
    yield
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE notes"))


@pytest.mark.usefixtures("notes")
def test_errors_do_not_repeat_the_saved_text(engine: Engine) -> None:
    with pytest.raises(DBAPIError) as error, session_scope(engine) as session:
        session.execute(text("INSERT INTO missing_table VALUES (:body)"), {"body": "PRIVATE"})

    assert "PRIVATE" not in str(error.value)


def count_notes(engine: Engine) -> int:
    with session_scope(engine) as session:
        count: int = session.execute(text("SELECT count(*) FROM notes")).scalar_one()
        return count


@pytest.mark.usefixtures("notes")
def test_changes_are_saved_when_the_block_succeeds(engine: Engine) -> None:
    with session_scope(engine) as session:
        session.execute(text("INSERT INTO notes VALUES ('kept')"))

    assert count_notes(engine) == 1


@pytest.mark.usefixtures("notes")
def test_changes_are_undone_when_the_block_fails(engine: Engine) -> None:
    with pytest.raises(RuntimeError), session_scope(engine) as session:
        session.execute(text("INSERT INTO notes VALUES ('lost')"))
        raise RuntimeError("something went wrong halfway")

    assert count_notes(engine) == 0
