"""Single-user dashboard actions for a locally operated QuantumReady instance."""

import os
import re
from ipaddress import ip_address
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from src import scanner


router = APIRouter(tags=["Assessments"])
_running = Lock()
_label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_domain = re.compile(rf"{_label}(?:\.{_label})+")


def approved_domains() -> list[str]:
    """Only an operator can configure targets. History never grants access."""
    approved = set()
    for entry in os.environ.get("QUANTUMREADY_DOMAINS", "").split(","):
        name = entry.strip().lower()
        if len(name) > 253 or not _domain.fullmatch(name):
            continue
        if name.endswith(".localhost") or name.rsplit(".", 1)[1].isdigit():
            continue
        try:
            ip_address(name)
        except ValueError:
            approved.add(name)
    return sorted(approved)


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hostname: str = Field(min_length=1, max_length=253)


class Receipt(BaseModel):
    hostname: str
    scan_id: int


@router.get("/api/assessment-targets")
def read_targets() -> list[str]:
    return approved_domains()


@router.post("/api/assessments", status_code=201)
def run_assessment(body: AssessmentRequest, request: Request) -> Receipt:
    """Run the existing scanner for one configured domain on this local server."""
    origin = request.headers.get("origin", "")
    if (
        request.url.hostname not in {"localhost", "127.0.0.1"}
        or not re.fullmatch(r"http://(?:localhost|127\.0\.0\.1)(?::[0-9]+)?", origin)
        or request.headers.get("x-quantumready") != "dashboard"
    ):
        raise HTTPException(403, "Start assessments from the local dashboard.")

    name = body.hostname.strip().lower()
    if name not in approved_domains():
        raise HTTPException(403, "This domain is not approved for assessment.")

    if not _running.acquire(blocking=False):
        raise HTTPException(409, "Another assessment is in progress.")
    try:
        scan_id = scanner.scan(name, verbose=False)
        if scan_id is None:
            raise HTTPException(502, "No scan saved. Check the FastAPI terminal.")
        return Receipt(hostname=name, scan_id=scan_id)
    finally:
        _running.release()
