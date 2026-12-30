# Optional browser checks

Run this smoke test after changing navigation, saved domains, history or reporting. It loads the production build in headless Chromium at widths of 1366, 390 and 320 pixels. Playwright serves the built files and fictional API responses from memory. No running dashboard, API server, local scan database or approved domain is required.

From the repository root, install the dashboard dependencies and build the app. Rebuild after frontend edits.

```bash
npm --prefix frontend ci
npm --prefix frontend run build
```

Install Playwright in the activated development virtual environment. The second command downloads Chromium and may require system dependencies on Linux.

```bash
python -m pip install playwright
python -m playwright install chromium
```

Run the checks from the repository root.

```bash
python -m tools.browser_smoke
```

To use an existing compatible Chromium executable instead of downloading one, set `QR_CHROMIUM` to its absolute path before running the script.

A successful run prints one pass per width. Checks cover keyboard focus, domain filtering and navigation, pagination and sorting, chart ranges, a selected PDF preview, CSV order and export controls after a failed lookup. Unexpected HTTP requests are blocked and fail the test. This checks the UI against fixed responses. Run the regular Python tests separately to check API behavior.
