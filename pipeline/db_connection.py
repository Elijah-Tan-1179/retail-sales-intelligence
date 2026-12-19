from pathlib import Path
from dotenv import load_dotenv
import psycopg2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    return psycopg2.connect()


if __name__ == "__main__":
    with get_connection() as conn:
        print("Database connection successful.")
