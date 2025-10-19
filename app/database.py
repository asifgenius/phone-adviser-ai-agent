from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import logging

logger = logging.getLogger(__name__)

def create_database_engine():
    try:
        if hasattr(settings, 'POSTGRES_URL') and settings.POSTGRES_URL and 'postgresql://' in settings.POSTGRES_URL:
            logger.info("Attempting PostgreSQL connection...")
            engine = create_engine(settings.POSTGRES_URL)
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            logger.info("PostgreSQL connection successful")
            return engine
    except Exception as e:
        logger.warning(f"PostgreSQL connection failed: {e}")
        logger.info("Falling back to SQLite...")
    
    sqlite_url = "sqlite:///./samsung_phones.db"
    logger.info(f"Using SQLite database: {sqlite_url}")
    return create_engine(sqlite_url, connect_args={"check_same_thread": False})

engine = create_database_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    Base.metadata.create_all(bind=engine)