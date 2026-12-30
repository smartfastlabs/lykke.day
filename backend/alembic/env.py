from logging.config import fileConfig

from sqlalchemy import NullPool, create_engine

from alembic import context
from lykke.infrastructure.database.tables import metadata
from lykke.infrastructure.database.utils import prepare_database_file

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)


def run_migrations() -> None:
    """Run migrations on the database in the settings."""
    engine = create_engine(f"sqlite:///{prepare_database_file()}", poolclass=NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=metadata,
            # SQLite can't change most things about a table, so Alembic copies it.
            render_as_batch=True,
            user_module_prefix="types.",
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
