from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env (parent directory)
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(env_path)

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://user:password@localhost:5432/linkedin_agent')

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


database_available = False
try:
    Base.metadata.create_all(bind=engine)
    database_available = True
    print("Database connection successful")
except Exception as e:
    print(
        f"Database schema init skipped or failed (is PostgreSQL running?): {e}"
    )