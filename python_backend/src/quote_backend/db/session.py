from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import os

from ..settings import get_settings
from ..services.logging_service import setup_logging, get_logger
import logging

settings = get_settings()
logger = get_logger(__name__)

logger.debug(f"Initializing database session with DATABASE_URL: {settings.DATABASE_URL}")

DATABASE_URL = os.getenv(settings.DATABASE_URL, "postgresql+psycopg://tndr22_user:tndr22_password@localhost:5432/tndr22_db")

engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(bind=engine)

