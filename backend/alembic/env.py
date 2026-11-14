"""Alembic environment: uses the app's own settings and models, so `alembic upgrade head` targets DATABASE_URL.

Create a migration after changing app/models.py:   alembic revision --autogenerate -m "what changed"
Apply on any database (also what the container does at start):   alembic upgrade head
"""
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app import models  # noqa: F401  (registers every table on Base.metadata)
from app.config import get_settings
from app.db import Base, normalise_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

URL = normalise_url(get_settings().database_url)
config.set_main_option("sqlalchemy.url", URL.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=URL, target_metadata=target_metadata, literal_binds=True, render_as_batch=URL.startswith("sqlite"))
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=URL.startswith("sqlite"), compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
