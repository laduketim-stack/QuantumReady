import logging
import sqlite3
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.assessments import router as assessments_router
from src.domains import router as domains_router
from src.expiration import expiration_info
from src.history import get_detailed_scan_history


logger = logging.getLogger(__name__)


app = FastAPI(
    title="QuantumReady",
    docs_url=None,
)
app.include_router(domains_router)
app.include_router(assessments_router)


@app.middleware("http")
async def prevent_api_caching(request: Request, call_next):
    """Keep history, assessment settings and errors out of HTTP caches."""
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


# Hostname validation

HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"

HOSTNAME_PATTERN = rf"^{HOST_LABEL}(?:\.{HOST_LABEL})*$"


# API response models

class SavedScan(BaseModel):

    id: int
    scan_time: str

    certificate_risk: str | None
    key_exchange: str | None
    key_exchange_risk: str | None

    tls_version: str | None
    public_key: str | None
    key_size: int | None

    curve: str | None
    signature_algorithm: str | None

    issuer: str | None

    not_valid_before_utc: str | None
    not_valid_after_utc: str | None

    days_remaining: int | None
    expiration_status: str


class HistoryResponse(BaseModel):

    hostname: str
    count: int
    scans: list[SavedScan]


# Scan history endpoint

@app.get(
    "/api/history",
    tags=["Scan history"],
    response_model=HistoryResponse,
)
def read_history(
    hostname: str = Query(
        min_length=1,
        max_length=253,
        pattern=HOSTNAME_PATTERN,
        description="Enter a hostname such as cloudflare.com",
    ),
):
    """Return saved scans newest first.

    Expiration uses the saved certificate and the current UTC time.
    Days remaining counts full 24-hour periods.
    Missing dates give null days.
    """

    try:
        scans = get_detailed_scan_history(hostname)
    except (OSError, sqlite3.Error):
        logger.warning("History lookup failed: storage unavailable")
        raise HTTPException(503, "Scan history is unavailable.") from None

    now = datetime.now(UTC)

    # Calculate expiration information for each saved scan

    for scan in scans:

        days, status = expiration_info(
            scan["not_valid_after_utc"],
            now,
        )

        scan["days_remaining"] = days

        scan["expiration_status"] = status

    return {
        "hostname": hostname,
        "count": len(scans),
        "scans": scans,
    }


# Custom Swagger UI theme

DARK_THEME = """
<style>
    html {
        color-scheme: dark;
        background: #0e101c;
    }

    body {
        margin: 0;
        background: linear-gradient(120deg, #23284f, #0e101c 65%);
        min-height: 100vh;
    }

    body::before {
        content: "";
        display: block;
        height: 4px;
        background: linear-gradient(
            90deg,
            #23284F,
            #403D6E,
            #826897,
            #DBA29E,
            #F4C99E
        );
    }

    #swagger-ui .swagger-ui {
        max-width: 1150px;
        margin: auto;
    }

    #swagger-ui .swagger-ui * {
        color: #e8eaf6;
        border-color: #46506c;
    }

    #swagger-ui svg {
        fill: #d8dcf7;
    }

    #swagger-ui a,
    #swagger-ui .opblock-summary-path {
        color: #92d7ff;
    }

    #swagger-ui .opblock-get {
        background: #18293f;
        border-color: #579cd0;
    }

    #swagger-ui :is(
        .opblock-section-header,
        .scheme-container,
        .model-container,
        .model-box,
        .models,
        .responses-wrapper,
        .opblock-body
    ) {
        background: #181d31;
    }

    #swagger-ui :is(input, select, textarea, pre, .microlight) {
        background: #101426;
        color: #eef1ff;
    }

    #swagger-ui :is(.opblock-summary-method, .btn.execute) {
        background: #2465a6;
    }

    #swagger-ui .info .title small {
        background: #473d71;
    }

    #swagger-ui .models button {
        background: transparent;
    }

    #swagger-ui .info a span {
        color: #92d7ff;
    }

    #swagger-ui .info .title small pre {
        background: transparent;
    }

    #swagger-ui .required::after {
        color: #ffa2af;
    }
</style>
"""


@app.get("/docs", include_in_schema=False)
def dark_docs():

    page = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="QuantumReady API",
    )

    html = page.body.decode()

    return HTMLResponse(
        html.replace("</head>", DARK_THEME + "</head>")
    )