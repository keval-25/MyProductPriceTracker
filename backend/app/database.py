import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings, DATA_DIR

# Determine Database URL
RAW_DB_URL = os.getenv("DATABASE_URL") or settings.DATABASE_URL

# Handle Heroku/Render postgres:// -> postgresql:// URI scheme update
if RAW_DB_URL and RAW_DB_URL.startswith("postgres://"):
    SQLALCHEMY_DATABASE_URL = RAW_DB_URL.replace("postgres://", "postgresql://", 1)
else:
    SQLALCHEMY_DATABASE_URL = RAW_DB_URL

connect_args = {}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
