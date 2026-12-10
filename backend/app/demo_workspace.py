"""Route business data by authenticated account ID. Identity stays in the primary DB."""
from functools import lru_cache
from pathlib import Path
from threading import Lock
from uuid import UUID

from alembic import command
from alembic.config import Config
from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool, StaticPool

from app.auth import get_current_user
from app.db_base import Base
from app.db_session import get_db, get_engine
from app.models import Role, User


@lru_cache(maxsize=8)
def demo_engine(account_id: UUID):
    return workspace_engine(get_engine(), account_id, "demo")


@lru_cache(maxsize=64)
def workspace_engine(primary, account_id, namespace):
    url = primary.url
    if url.get_backend_name() == "postgresql":
        return create_engine(url, poolclass=NullPool, connect_args={
            "options": f"-csearch_path={namespace}_{account_id.hex}"
        })
    if url.get_backend_name() == "sqlite":
        options = {"connect_args": {"check_same_thread": False}}
        if url.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
        else:
            path = Path(url.database)
            url = url.set(database=str(path.with_name(f"{path.stem}.{namespace}-{account_id.hex}.sqlite")))
        return create_engine(url, **options)
    raise ValueError("Unsupported demo database")


def prepare_demo(account_id: UUID):
    engine = demo_engine(account_id)
    prepare_schema(engine, f"demo_{account_id.hex}")


def prepare_schema(engine, schema):
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
        return
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(:schema))"), {"schema": schema})
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS {schema}'))
    with engine.begin() as connection:
        # A schema-specific transaction lock serializes concurrent migrations.
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(current_schema()))"))
        root = Path(__file__).resolve().parent.parent
        config = Config(str(root / "alembic.ini"))
        config.set_main_option("script_location", str(root / "migrations"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


# Alembic also uses process-local context while running migrations.
_provision_lock = Lock()


@lru_cache(maxsize=64)
def personal_engine(primary, account_id, role_id, role_name, email, name):
    engine = workspace_engine(primary, account_id, "personal")
    with _provision_lock:
        prepare_schema(engine, f"personal_{account_id.hex}")
        with Session(engine) as workspace, workspace.begin():
            if engine.dialect.name == "postgresql":
                workspace.execute(text("SELECT pg_advisory_xact_lock(hashtext(current_schema()))"))
            if workspace.get(Role, role_id) is None:
                workspace.add(Role(id=role_id, name=role_name))
                workspace.flush()
            mirror = workspace.get(User, account_id)
            if mirror is None:
                mirror = User(id=account_id, password_hash="disabled")
                workspace.add(mirror)
            mirror.role_id, mirror.email, mirror.full_name = role_id, email, name
    return engine


def inventory_db(user: User = Depends(get_current_user), primary: Session = Depends(get_db)):
    if user.private_demo:
        engine = demo_engine(user.id)
    elif user.personal_inventory:
        role = primary.get(Role, user.role_id)
        engine = personal_engine(primary.get_bind(), user.id, role.id, role.name, user.email, user.full_name)
    else:
        yield primary
        return
    with Session(engine, expire_on_commit=False) as session:
        yield session
