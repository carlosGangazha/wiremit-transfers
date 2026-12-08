import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()  # reads .env into os.environ (won't override vars already set in the shell)


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to your .env file.")
    return url


def get_conn():
    """FastAPI dependency: one connection per request.

    The `with` block commits if the request succeeds and rolls back if an
    exception is raised, so a failed request never leaves half-saved data.
    """
    with psycopg.connect(database_url(), row_factory=dict_row, connect_timeout=3) as conn:
        yield conn