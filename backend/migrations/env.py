from alembic import context

# Importing the models registers their tables on Base.metadata.
import app.accounts.models
import app.invoices.models
import app.invoices.run_models  # noqa: F401
from app.config import Settings
from app.db import Base, make_engine


def database_url() -> str:
    """Use the test database when a test provides one, otherwise the one in the settings."""
    given = context.config.attributes.get("database_url")
    return str(given) if given else Settings().database_url.get_secret_value()


engine = make_engine(database_url())
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
