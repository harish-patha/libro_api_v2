from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from dotenv import load_dotenv
import os
from sqlalchemy.orm import declarative_base

load_dotenv()
Base = declarative_base()

db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url or "")
SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
        
    finally:
        db.close()


