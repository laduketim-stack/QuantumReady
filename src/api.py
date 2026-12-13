from fastapi import FastAPI, Query
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from src.history import get_scan_history

app = FastAPI(title="QuantumReady", docs_url=None)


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
        title="QuantumReady API"
    )

    html = page.body.decode()

    return HTMLResponse(
        html.replace("</head>", DARK_THEME + "</head>")
    )


HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
HOSTNAME_PATTERN = rf"^{HOST_LABEL}(?:\.{HOST_LABEL})*$"


@app.get("/api/history", tags=["Scan history"])
def read_history(
    hostname: str = Query(
        min_length=1,
        max_length=253,
        pattern=HOSTNAME_PATTERN,
        description="Enter a hostname such as cloudflare.com"
    )
):
    rows = get_scan_history(hostname)
    scans = []

    for scan_id, time, cert, group, risk in rows:
        scans.append({
            "id": scan_id,
            "scan_time": time,
            "certificate_risk": cert,
            "key_exchange": group,
            "key_exchange_risk": risk
        })

    return {
        "hostname": hostname,
        "count": len(scans),
        "scans": scans
    }