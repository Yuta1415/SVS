from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .core.config import settings

# Local dev defaults to SQLite (one file, no install). Compose and real
# deployments override DATABASE_URL, so the engine must follow the setting
# instead of hardcoding one backend: API and worker containers have to point at
# the same database or scan results are written to a database nobody reads.
_connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False, "timeout": 30}

engine = create_engine(settings.DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
