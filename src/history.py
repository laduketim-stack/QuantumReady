import sqlite3
from contextlib import closing

from src.database import DB_PATH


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


def get_detailed_scan_history(hostname, db_path=DB_PATH):
    """Return named fields for the history API."""

    with closing(sqlite3.connect(db_path)) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT
                id,
                scan_time,
                certificate_risk,
                key_exchange,
                key_exchange_risk,
                tls_version,
                public_key,
                key_size,
                curve,
                signature_algorithm,
                issuer,
                not_valid_before_utc,
                not_valid_after_utc
            FROM scans
            WHERE hostname = ?
            ORDER BY scan_time DESC, id DESC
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