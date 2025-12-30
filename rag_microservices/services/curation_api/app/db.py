import contextlib
from typing import Iterator

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import get_settings


@contextlib.contextmanager
def get_connection() -> Iterator[psycopg2.extensions.connection]:
    settings = get_settings()
    conn = psycopg2.connect(
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        cursor_factory=RealDictCursor,
    )
    try:
        yield conn
    finally:
        conn.close()
