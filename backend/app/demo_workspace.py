"""Route business data by authenticated account ID. Identity stays in the primary DB."""
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from alembic import command
from alembic.config import Config
from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import get_current_user
from app.db_base import Base
from app.db_session import get_db, get_engine
from app.models import User


@lru_cache(maxsize=8)
def demo_engine(account_id: UUID):
    url = get_engine().url
    if url.get_backend_name() == "postgresql":
        return create_engine(url, pool_pre_ping=True, connect_args={
            "options": f"-csearch_path=demo_{account_id.hex}"
        })
    if url.get_backend_name() == "sqlite":
        options = {"connect_args": {"check_same_thread": False}}
        if url.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
        else:
            path = Path(url.database)
            url = url.set(database=str(path.with_name(f"{path.stem}.demo-{account_id.hex}.sqlite")))
        return create_engine(url, **options)
    raise ValueError("Unsupported demo database")


def prepare_demo(account_id: UUID):
    engine = demo_engine(account_id)
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
        return
    with get_engine().begin() as connection:
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS demo_{account_id.hex}'))
    with engine.begin() as connection:
        # A schema-specific transaction lock serializes concurrent migrations.
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(current_schema()))"))
        root = Path(__file__).resolve().parent.parent
        config = Config(str(root / "alembic.ini"))
        config.set_main_option("script_location", str(root / "migrations"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def inventory_db(user: User = Depends(get_current_user), primary: Session = Depends(get_db)):
    if user.private_demo:
        with Session(demo_engine(user.id), expire_on_commit=False) as session:
            yield session
    else:
        yield primary
