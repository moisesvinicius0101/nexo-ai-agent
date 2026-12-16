
from collections.abc import Generator
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL não definida")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = f"postgresql://{DATABASE_URL[len('postgres://'):]}"

database_url = make_url(DATABASE_URL)
if database_url.get_backend_name() == "postgresql" and "sslmode" not in database_url.query:
    database_url = database_url.update_query_dict({"sslmode": "require"})
DATABASE_URL = database_url.render_as_string(hide_password=False)

if database_url.get_backend_name() == "sqlite":
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()