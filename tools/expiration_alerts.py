"""Report expiration warnings from the latest saved scan for each hostname."""

import argparse
import sqlite3
import sys
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from src.database import DB_PATH
from src.expiration import expiration_info


def report(db_path: Path, now: datetime) -> str:
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(scans)")}
        # Pre-migration databases have no expiration dates.
        expiry = "not_valid_after_utc" if "not_valid_after_utc" in columns else "NULL"
        rows = db.execute(f"""
            SELECT hostname, id, expires_at
            FROM (
                SELECT hostname, id, {expiry} AS expires_at,
                       ROW_NUMBER() OVER (
                           PARTITION BY hostname ORDER BY scan_time DESC, id DESC
                       ) AS position
                FROM scans
            )
            WHERE position = 1
            ORDER BY hostname
        """).fetchall()

    if not rows:
        return "No saved scans."

    alerts = []
    for host, scan_id, expires_at in rows:
        days, status = expiration_info(
            expires_at if isinstance(expires_at, str) else None, now
        )
        if status == "Outside warning window":
            continue
        if status == "Expiring soon":
            status += f" ({days} full days left)" if days != 1 else " (1 full day left)"
        elif status == "Unknown":
            status = "Unknown expiration"
        alerts.append(f"{ascii(host)} (scan #{scan_id}) - {status}")

    return "\n".join(alerts) or "No expiration alerts for saved certificates."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DB_PATH,
                        help="path to an existing QuantumReady database")
    parser.add_argument("--watch", type=int, metavar="SECONDS",
                        help="repeat every 1 to 86400 seconds and print changes")
    args = parser.parse_args(argv)
    if args.watch is not None and not 1 <= args.watch <= 86400:
        parser.error("--watch must be between 1 and 86400 seconds")

    previous = None
    try:
        while True:
            now = datetime.now(UTC)
            current = report(args.database, now)
            if current != previous:
                print(f"{now:%Y-%m-%d %H:%M:%S} UTC\n{current}", flush=True)
                previous = current
            if args.watch is None:
                return 0
            time.sleep(args.watch)
    except KeyboardInterrupt:
        return 0
    except (OSError, sqlite3.Error):
        print("Cannot read scan history. Check the database path and schema.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
