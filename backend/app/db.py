from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum

from sqlalchemy import Engine, Enum, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    """Parent of every table. The names make database errors and migrations easy to read."""

    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )


def text_enum(values: type[StrEnum], name: str) -> Enum:
    """Store a fixed list of words as text, and let the database refuse any other word."""
    return Enum(
        values,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


def make_engine(database_url: str) -> Engine:
    # pool_pre_ping replaces connections that died, for example after a database restart.
    # hide_parameters keeps the text of invoices out of error messages.
    return create_engine(database_url, pool_pre_ping=True, hide_parameters=True)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """Save every change made in the block, or none of them if it fails."""
    with Session(engine) as session, session.begin():
        yield session
