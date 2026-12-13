import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "quantumready.db"


def initialize_database(db_path=DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(db_path)) as connection:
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

        connection.commit()


def save_scan(hostname, tls_version, public_key, key_size,
              certificate_risk, key_exchange, key_exchange_risk,
              *, db_path=DB_PATH):

    values = (
        hostname, tls_version, public_key, key_size,
        certificate_risk, key_exchange, key_exchange_risk
    )

    with closing(sqlite3.connect(db_path)) as connection:
        cursor = connection.execute("""
            INSERT INTO scans (
                hostname, tls_version, public_key, key_size,
                certificate_risk, key_exchange, key_exchange_risk
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, values)

        connection.commit()
        return cursor.lastrowid


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")