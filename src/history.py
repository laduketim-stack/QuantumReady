import sqlite3
from contextlib import closing
from src.database import DB_PATH


def get_risk_summary(hostname, db_path=DB_PATH):
    with closing(sqlite3.connect(db_path)) as connection:
        cursor = connection.execute("""
            SELECT certificate_risk, key_exchange, key_exchange_risk, COUNT(*)
            FROM scans
            WHERE hostname = ?
            GROUP BY certificate_risk, key_exchange, key_exchange_risk
            ORDER BY COUNT(*) DESC, key_exchange
        """, (hostname,))

        return cursor.fetchall()


def get_scan_history(hostname, db_path=DB_PATH):
    with closing(sqlite3.connect(db_path)) as connection:
        cursor = connection.execute("""
            SELECT id, scan_time, certificate_risk,
                   key_exchange, key_exchange_risk
            FROM scans
            WHERE hostname = ?
            ORDER BY scan_time DESC, id DESC
        """, (hostname,))

        return cursor.fetchall()


if __name__ == "__main__":
    domain = input("Enter a saved domain: ").strip()
    history = get_scan_history(domain)

    if not history:
        print("No saved scans for this domain.")

    else:
        print("\nScan history (newest first)")

        for scan_id, time, cert, group, risk in history:
            print(f"#{scan_id} | {time} UTC | {cert} | "
                  f"{group or 'Unavailable'} | {risk or 'Unavailable'}")

        print("\nRisk summary")

        for cert, group, risk, count in get_risk_summary(domain):
            print(f"{count} scan(s) | {cert} | "
                  f"{group or 'Unavailable'} | {risk or 'Unavailable'}")