"""Read the most recent saved scan for every domain without modifying SQLite."""

from pathlib import Path

from src.history import scan_reader


def latest_scans(path: Path) -> list[dict]:
    with scan_reader(path) as (db, fields):
        if db is None:
            return []

        # Count from the covering index when present. Resolve ties only at
        # each host's newest timestamp before retrieving full metadata.
        rows = db.execute(f"""
            WITH counts AS (
                SELECT hostname, MAX(scan_time) AS latest_time, COUNT(*) AS scan_count
                FROM scans
                WHERE TRIM(hostname) <> ''
                GROUP BY hostname
            ), winners AS (
                SELECT MAX(s.id) AS id, c.scan_count
                FROM counts AS c JOIN scans AS s
                  ON s.hostname = c.hostname AND s.scan_time = c.latest_time
                GROUP BY c.hostname, c.scan_count
            )
            SELECT s.hostname, w.scan_count, s.id, s.scan_time, {fields}
            FROM winners AS w JOIN scans AS s ON s.id = w.id
            ORDER BY s.scan_time DESC, s.id DESC
        """)
        return [dict(row) for row in rows]
