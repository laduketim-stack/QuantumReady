import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "quantumready.db"


# Additional certificate metadata columns

CERTIFICATE_COLUMNS = (
    "curve",
    "signature_algorithm",
    "issuer",
    "not_valid_before_utc",
    "not_valid_after_utc",
)


def initialize_database(db_path=DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(db_path)) as connection:

        connection.execute("BEGIN IMMEDIATE")

        # Create the original table if it does not exist

        connection.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY,
                hostname TEXT NOT NULL,
                scan_time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                tls_version TEXT,
                public_key TEXT,
                key_size INTEGER,
                certificate_risk TEXT,
                key_exchange TEXT,
                key_exchange_risk TEXT
            )
        """)

        # Identify existing database columns

        existing = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(scans)"
            )
        }

        # Add missing certificate metadata columns.
        # Column names come exclusively from the fixed list above.

        for column in CERTIFICATE_COLUMNS:
            if column not in existing:
                connection.execute(
                    f"ALTER TABLE scans ADD COLUMN {column} TEXT"
                )

        # Cover domain grouping and newest-first lookup, including timestamp ties.
        connection.execute("""
            CREATE INDEX IF NOT EXISTS scans_by_host_time
            ON scans(hostname, scan_time DESC, id DESC)
        """)
        connection.commit()


def save_scan(
    hostname,
    tls_version,
    public_key,
    key_size,
    certificate_risk,
    key_exchange,
    key_exchange_risk,
    *,
    db_path=DB_PATH,
    curve=None,
    signature_algorithm=None,
    issuer=None,
    not_valid_before_utc=None,
    not_valid_after_utc=None,
):

    values = (
        hostname,
        tls_version,
        public_key,
        key_size,
        certificate_risk,
        key_exchange,
        key_exchange_risk,
        curve,
        signature_algorithm,
        issuer,
        not_valid_before_utc,
        not_valid_after_utc,
    )

    with closing(sqlite3.connect(db_path)) as connection:

        cursor = connection.execute("""
            INSERT INTO scans (
                hostname,
                tls_version,
                public_key,
                key_size,
                certificate_risk,
                key_exchange,
                key_exchange_risk,
                curve,
                signature_algorithm,
                issuer,
                not_valid_before_utc,
                not_valid_after_utc
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, values)

        connection.commit()

        return cursor.lastrowid


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")