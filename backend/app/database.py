import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL

ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "shiftaro"),
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
    port=int(os.getenv("POSTGRES_PORT", "5432")),
    database=os.getenv("POSTGRES_DB", "shiftaro"),
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)