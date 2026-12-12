import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

RAIZ = Path(__file__).resolve().parents[1]
load_dotenv(RAIZ / ".env")


def conectar(database_url: str | None = None):
    url = database_url or os.getenv("DATABASE_URL")
    if not url:
        raise ValueError("Configura DATABASE_URL en el entorno o en el archivo .env.")
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)
