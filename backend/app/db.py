"""PostgreSQL. Połączenie opisują zmienne PG* (libpq)."""

from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

pool = ConnectionPool(
    open=False, min_size=1, max_size=10, timeout=10, kwargs={"row_factory": dict_row}
)


def migrate(c) -> None:
    c.execute("SELECT pg_advisory_xact_lock(1)")
    c.execute("CREATE TABLE IF NOT EXISTS migrations (name text PRIMARY KEY)")
    done = {r["name"] for r in c.execute("SELECT name FROM migrations")}
    for file in sorted((Path(__file__).parent / "migrations").glob("*.sql")):
        if file.name not in done:
            c.execute(file.read_text())
            c.execute("INSERT INTO migrations VALUES (%s)", [file.name])
