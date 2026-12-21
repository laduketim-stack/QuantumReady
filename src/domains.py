"""List the domains that already have history in the local database."""

import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from src.database import DB_PATH


router = APIRouter()


class SavedDomain(BaseModel):
    hostname: str
    count: int


def saved_domains(path: Path) -> list[SavedDomain]:
    # Before the first scan, a lookup must not create a database.
    if not path.exists():
        return []

    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='scans'"
        ).fetchone():
            return []

        # Preserve exact spelling so every option matches the existing history query.
        rows = db.execute("""
            SELECT hostname, COUNT(*)
            FROM scans
            WHERE TRIM(hostname) <> ''
            GROUP BY hostname
            ORDER BY MAX(scan_time) DESC, hostname
        """)
        return [SavedDomain(hostname=name, count=count) for name, count in rows]


@router.get("/api/domains", tags=["Scan history"])
def read_domains(response: Response) -> list[SavedDomain]:
    """Return saved hostnames and scan counts, most recently scanned first."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return saved_domains(DB_PATH)
    except (sqlite3.Error, OSError) as error:
        raise HTTPException(503, "Saved domains are unavailable.") from error
