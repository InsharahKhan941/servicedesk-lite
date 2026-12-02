from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import MetaData, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import Settings, get_settings, schema_name

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(schema=schema_name(), naming_convention=NAMING)


def connect_args(sslmode: str, sslrootcert: str | None) -> dict:
    """libpq options. These override anything in the URL query (e.g. a stray sslmode=require)."""
    args = {"sslmode": sslmode, "connect_timeout": 10, "application_name": "servicedesk-lite"}
    if sslrootcert:
        args["sslrootcert"] = sslrootcert
    return args


def make_engine(url: str, settings: Settings, **overrides) -> Engine:
    # Small pool: every Gunicorn worker holds its own pool. V2 runs two web apps on the same
    # sdl_app role (CONNECTION LIMIT 15): 2 apps x 2 workers x (2 + 1 overflow) = 12 at most.
    # The readiness probe borrows from this pool (no extra connection); see docs/V2_CHANGES.md.
    options = dict(
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
        connect_args=connect_args(settings.db_sslmode, settings.db_sslrootcert),
    )
    options.update(overrides)
    return create_engine(url, **options)


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return make_engine(settings.database_url, settings)


@lru_cache
def session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = session_factory()()
    try:
        yield db
    finally:
        db.close()
