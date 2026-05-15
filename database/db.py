"""
ShopOS — Database Manager
Handles DB init, session creation, and first-run setup.
"""

import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from database.models import Base, ShopSettings

# DB lives next to the executable / in the working directory
DB_PATH = Path("shop.db")
DB_URL  = f"sqlite:///{DB_PATH}"

engine  = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False},
    echo=False                          # set True to log SQL during dev
)

# Enable WAL mode for SQLite — faster writes, safe concurrent reads
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()

SessionFactory = sessionmaker(bind=engine, autoflush=True, autocommit=False)
Session        = scoped_session(SessionFactory)


def init_db():
    """Create all tables and seed default settings if first run."""
    Base.metadata.create_all(engine)
    _seed_defaults()


def _seed_defaults():
    """Insert default ShopSettings row on first run."""
    session = Session()
    try:
        if not session.query(ShopSettings).first():
            session.add(ShopSettings(id=1))
            session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def get_session():
    """Return a new DB session. Caller must close it."""
    return Session()


def get_settings(session=None) -> ShopSettings:
    """Return the singleton ShopSettings row."""
    close_after = session is None
    if session is None:
        session = Session()
    try:
        s = session.query(ShopSettings).filter_by(id=1).first()
        return s
    finally:
        if close_after:
            session.close()
