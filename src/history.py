import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from src.database import CERTIFICATE_COLUMNS, DB_PATH


def get_risk_summary(hostname, db_path=DB_PATH):

    with closing(sqlite3.connect(db_path)) as connection:

        cursor = connection.execute("""
            SELECT
                certificate_risk,
                key_exchange,
                key_exchange_risk,
                COUNT(*)
            FROM scans
            WHERE hostname = ?
            GROUP BY
                certificate_risk,
                key_exchange,
                key_exchange_risk
            ORDER BY COUNT(*) DESC, key_exchange
        """, (hostname,))

        return cursor.fetchall()


def get_scan_history(hostname, db_path=DB_PATH):
    """Keep the five-column format used by the CLI."""

    with closing(sqlite3.connect(db_path)) as connection:

        cursor = connection.execute("""
            SELECT
                id,
                scan_time,
                certificate_risk,
                key_exchange,
                key_exchange_risk
            FROM scans
            WHERE hostname = ?
            ORDER BY scan_time DESC, id DESC
        """, (hostname,))

        return cursor.fetchall()


# Older databases can lack some or all of these fields. Only known names
# enter the projection, even if the local table contains extra columns.
OPTIONAL_FIELDS = (
    "certificate_risk", "key_exchange", "key_exchange_risk",
    "tls_version", "public_key", "key_size", *CERTIFICATE_COLUMNS,
)


@contextmanager
def scan_reader(path):
    """Share a read-only, legacy-compatible projection between both dashboard views."""
    path = Path(path)
    try:
        path.stat()
    except FileNotFoundError:
        yield None, ""
        return

    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        columns = {row["name"] for row in db.execute("PRAGMA table_info(scans)")}
        if not columns:
            yield None, ""
            return
        fields = ", ".join(
            f"s.{name}" if name in columns else f"NULL AS {name}"
            for name in OPTIONAL_FIELDS
        )
        yield db, fields


def get_detailed_scan_history(hostname, db_path=DB_PATH):
    """Return named fields for the history API without creating a database."""
    with scan_reader(db_path) as (db, fields):
        if db is None:
            return []
        rows = db.execute(f"""
            SELECT s.id, s.scan_time, {fields}
            FROM scans AS s
            WHERE s.hostname = ?
            ORDER BY s.scan_time DESC, s.id DESC
        """, (hostname,))
        return [dict(row) for row in rows]


if __name__ == "__main__":

    domain = input("Enter a saved domain: ").strip()

    history = get_scan_history(domain)

    if not history:

        print("No saved scans for this domain.")

    else:

        print("\nScan history (newest first)")

        for scan_id, time, cert, group, risk in history:

            print(
                f"#{scan_id} | {time} UTC | {cert} | "
                f"{group or 'Unavailable'} | "
                f"{risk or 'Unavailable'}"
            )

        print("\nRisk summary")

        for cert, group, risk, count in get_risk_summary(domain):

            print(
                f"{count} scan(s) | {cert} | "
                f"{group or 'Unavailable'} | "
                f"{risk or 'Unavailable'}"
            )