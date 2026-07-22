import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./research_portal.db")
# Some providers (Render, Heroku) hand out "postgres://" URLs, which SQLAlchemy
# 1.4+ no longer recognizes as a dialect — normalize to "postgresql://".
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {"connect_timeout": 10}
)
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    # Without this, a connection left open across a DB restart looks fine to
    # the pool but hangs indefinitely on first use against the dead socket.
    # pre_ping tests it (and transparently reconnects) before handing it out;
    # recycle proactively drops connections older than 5 minutes as a backstop.
    pool_pre_ping=True,
    pool_recycle=300,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
