"""Optional offline UI checks. See docs/browser-checks.md for setup."""

import csv
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
ORIGIN = "http://127.0.0.1:5173"
TARGET = "portal.test"
ISSUER = "CN=Example <Test>, Inc."


def scan(number, expired=False):
    return {
        "id": number, "scan_time": f"2026-12-20 01:00:{number:02d}",
        "tls_version": "TLSv1.3", "issuer": ISSUER,
        "public_key": "ECC", "key_size": 256, "curve": "secp256r1",
        "signature_algorithm": "ECDSA_WITH_SHA256", "certificate_risk": "Vulnerable",
        "key_exchange": "X25519", "key_exchange_risk": "Quantum-vulnerable",
        "not_valid_before_utc": "2026-01-01T00:00:00Z",
        "not_valid_after_utc": "2026-12-21T00:00:00Z" if expired else "2027-01-10T00:00:00Z",
        "days_remaining": 0 if expired else 19,
        "expiration_status": "Expired" if expired else "Expiring soon",
    }


def intercept(context, errors):
    histories = {"other.test": [scan(27, True)], TARGET: [scan(i) for i in range(26, 0, -1)]}
    domains = [{"hostname": h, "count": len(s)} for h, s in histories.items()]
    inventory = [{"hostname": h, "scan_count": len(s), "latest": s[0]} for h, s in histories.items()]

    def respond(route):
        request = route.request
        url = urlsplit(request.url)
        if request.method == "GET" and request.url.startswith(ORIGIN + "/"):
            if url.path == "/api/domains":
                return route.fulfill(json=domains)
            if url.path == "/api/assessment-targets":
                return route.fulfill(json=[TARGET])
            if url.path == "/api/inventory":
                return route.fulfill(json={"count": len(inventory), "domains": inventory})
            if url.path == "/api/history":
                host = parse_qs(url.query).get("hostname", [""])[0]
                if host == "unavailable.test":
                    return route.fulfill(status=503, json={"detail": "History unavailable."})
                if host in histories:
                    scans = histories[host]
                    return route.fulfill(json={"hostname": host, "count": len(scans), "scans": scans})
            asset = (DIST / (url.path.lstrip("/") or "index.html")).resolve()
            if asset.is_relative_to(DIST) and asset.is_file():
                return route.fulfill(path=asset)
        errors.append(f"Unexpected request {request.method} {request.url}")
        route.abort()

    context.route("**/*", respond)


def fits(page):
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= page.viewport_size["width"], f"Horizontal overflow at {page.url}: {width}px"


def exercise(page):
    page.goto(ORIGIN)
    expect(page.get_by_role("table", name="Saved scans for other.test")).to_be_visible()
    trigger = page.get_by_role("button", name="New assessment")
    trigger.press("Enter")
    expect(page.get_by_label("Approved domain")).to_be_focused()
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()
    fits(page)

    page.get_by_role("button", name="Saved domains", exact=True).press("Enter")
    search = page.get_by_label("Filter by hostname")
    other = page.get_by_role("button", name="Open other.test")
    expect(other).to_be_visible()
    fits(page)
    search.fill("absent")
    expect(page.get_by_text("No matching domains.")).to_be_visible()
    page.get_by_role("button", name="Clear filters").click()
    expect(other).to_be_visible()
    search.fill("PORTAL")
    expect(other).to_have_count(0)
    page.get_by_role("button", name=f"Open {TARGET}").press("Enter")

    table = page.get_by_role("table", name=f"Saved scans for {TARGET}")
    rows = table.get_by_role("button", name="Details for scan")
    expect(rows).to_have_count(25)
    previous = page.get_by_role("button", name="Previous page")
    expect(previous).to_be_disabled()
    page.get_by_role("button", name="Next page").click()
    expect(rows).to_have_count(1)
    expect(rows).to_have_accessible_name("Details for scan 1")
    table.get_by_role("button", name="Scan ID").click()
    expect(previous).to_be_disabled()
    expect(rows).to_have_count(25)
    expect(rows.first).to_have_accessible_name("Details for scan 1")

    page.get_by_text("Scan breakdown", exact=True).press("Enter")
    chart = page.get_by_role("figure").first
    expect(chart).to_contain_text("26 of 26")
    page.get_by_label("Include").select_option(label="Latest 10 scans")
    expect(chart).to_contain_text("10 of 10")
    fits(page)

    page.get_by_label("Report scan").select_option("1")
    with page.expect_popup() as popup:
        page.get_by_role("button", name="PDF preview").click()
    report = popup.value
    expect(report).to_have_title(f"QuantumReady-{TARGET}-scan-1")
    expect(report.get_by_role("main")).to_contain_text(ISSUER)
    fits(report)
    report.emulate_media(media="print")
    expect(report.get_by_role("button", name="Print / Save as PDF")).to_be_hidden()
    assert report.pdf(format="A4").startswith(b"%PDF-")
    report.close()

    with page.expect_download() as event:
        page.get_by_role("button", name="Export CSV").click()
    with event.value.path().open(encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream))
    assert [int(r["id"]) for r in records] == list(range(26, 0, -1))
    assert all(r["hostname"] == TARGET and r["issuer"] == ISSUER for r in records)

    host = page.get_by_label("Hostname", exact=True)
    host.fill("unavailable.test")
    expect(page.get_by_role("button", name="Export CSV")).to_have_count(0)
    host.press("Enter")
    expect(page.get_by_role("alert")).to_be_visible()
    expect(page.get_by_role("button", name="PDF preview")).to_have_count(0)


def main():
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build the dashboard first with npm --prefix frontend run build")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("QR_CHROMIUM"))
        for width in (1366, 390, 320):
            errors = []
            context = browser.new_context(
                viewport={"width": width, "height": 800}, service_workers="block"
            )
            context.set_default_timeout(5000)
            context.on("weberror", lambda event: errors.append(str(event.error)))
            intercept(context, errors)
            try:
                exercise(context.new_page())
            finally:
                context.close()
                if errors:
                    print(*errors, sep="\n")
            assert not errors, errors
            print(f"Passed at {width}px")
        browser.close()


if __name__ == "__main__":
    main()
