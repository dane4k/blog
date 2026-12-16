from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, make_url, pool

from core.config import Settings
from db.database import Base, to_sync_database_url
from models import (
    Article,
    ArticleView,
    Category,
    Comment,
    Like,
    RefreshToken,
    User,
)

MODEL_TYPES = (
    Article,
    ArticleView,
    Category,
    Comment,
    Like,
    RefreshToken,
    User,
)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = config.attributes.get("database_url")
if not database_url:
    database_url = to_sync_database_url(Settings().database_url)
parsed_url = make_url(database_url)
if parsed_url.database and parsed_url.database != ":memory:":
    Path(parsed_url.database).expanduser().resolve().parent.mkdir(
        parents=True,
        exist_ok=True,
    )
config.set_main_option("sqlalchemy.url", database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_as_batch=url.startswith("sqlite"),
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
