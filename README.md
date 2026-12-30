# QuantumReady

QuantumReady tracks changes in a website’s TLS configuration over time. It reports the certificate public key and the negotiated key exchange separately, so you can see when one changes while the other stays the same.

[Run the local demo](#try-it-locally) · [How it works](#how-it-works) · [Run the tests](#verification)

![QuantumReady overview showing an ECC certificate, a hybrid key exchange and 19 days until expiration](docs/screenshots/overview.webp)

*All three screenshots use fictional preview data for `portal.example`.*

## Compare scans

The negotiated group changed from `X25519` to `X25519MLKEM768`. The dashboard highlights the new group and its updated risk classification. The other nine fields stayed the same, including the certificate public key.

![Scan comparison showing two changed fields, nine unchanged fields and no missing values](docs/screenshots/comparison.webp)

## Inspect a saved certificate

Expand the issuer row to see the curve, signature algorithm, validity period and TLS connection details. In this example, the saved certificate has expired. A fresh assessment can show whether the site has replaced it.

![Expanded certificate showing the issuer, UTC validity dates, expired status and TLS 1.3 connection](docs/screenshots/certificate.webp)

## Work with saved scans

[Review all saved domains](docs/saved-domains.md) by certificate expiration, filter by hostname and open a domain’s full history. Try the optional demo with four fictional domains using `python tools/demo.py --examples`.

- [Compare classification counts](docs/history-analytics.md) across all saved scans for one domain or just its latest ten.
- [Save a PDF report](docs/assessment-reports.md) for one scan using the browser print dialog. CSV still exports the entire loaded history.
- [Check certificate expiration](docs/expiration-alerts.md) with `python -m tools.expiration_alerts`. Add `--watch 300` to check the local database every five minutes and print changes. This does not contact websites or send notifications.

Dashboard assessments log failure categories. The scanner CLI still prints detailed results, and server access logs may include hostnames in request URLs. Keep logs and exports private.

## Try it locally

The demo runs a temporary TLS server on loopback and generates a certificate for `portal.test`. It uses a disposable SQLite database and trusts the test certificate only inside the demo. You do not need a public domain or a hosts file entry. Stop any existing API server on port 8000 first.

Use Ubuntu or WSL2 with Python 3.12, the Node.js version in [frontend/.nvmrc](frontend/.nvmrc), npm and OpenSSL. Run both terminals from the repository root.

**Terminal 1** creates the Python environment and starts the local demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python tools/demo.py
```

**Terminal 2** installs the frontend dependencies and starts Vite.

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite, usually [http://127.0.0.1:5173](http://127.0.0.1:5173). Keep both terminals running.

1. Choose **Saved scans** on Overview. Select **New assessment**, then run it for **portal.test**.
2. Repeat once. In **Scan history**, compare the two saved records. A stable server with both probes successful should show 11 unchanged fields.
3. Choose **Export CSV** to download the selected domain's entire loaded history, newest first. The comparison filter only affects the display.
4. In development, select **Example · Compare scans** to see a simulated change from X25519 to X25519MLKEM768. Preview data stays separate from saved scans and cannot be exported.

Press Ctrl+C in Terminal 1 to discard the demo database and certificate. Export before stopping if you want a copy.

## How it works

| Component | Role |
| --- | --- |
| Python and cryptography | Validate the TLS connection and extract the certificate key, issuer, signature and validity dates |
| OpenSSL | Make a separate TLS 1.3 connection to observe the negotiated group |
| SQLite | Store timestamped observations and preserve older scans during schema updates |
| FastAPI | Provide saved domains, history, expiration calculations and locally approved assessments |
| React and TypeScript | Display risk indicators, sortable history, field comparisons, charts, PDF previews and CSV downloads |

The two connections can reach different backends. A failed second probe leaves the certificate record available. Missing comparison values count as incomplete. Expiration is calculated when history is loaded, so refresh before exporting. CSV timestamps are UTC, missing fields are blank and formula-like strings receive a leading apostrophe.

**Interpretation.** “Vulnerable” describes the project's quantum-risk classification for the recorded algorithm. It does not demonstrate a compromise. One negotiated group describes one client connection. The application does not enumerate all supported groups or assess an entire certificate chain for quantum readiness.

## Persistent local mode

With the virtual environment active, run the following in Terminal 1 instead of the demo.

```bash
python -m src.database
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

The API stores history in `data/quantumready.db`. See [API documentation](http://127.0.0.1:8000/docs). Assessments initiated from the dashboard are disabled by default. An operator can set `QUANTUMREADY_DOMAINS` to a comma-separated list of authorized, exact hostnames before starting the API. Saved history does not grant permission. The standalone CLI is separate from this dashboard restriction.

The regular scanner expects a compatible OpenSSL executable at `.tools/openssl-pq/bin/openssl` and the Ubuntu CA bundle. The demo alone can fall back to `/usr/bin/openssl`. Available groups depend on the local build. Keep this single-user application on loopback. It has no user accounts, and the assessment lock is per process. Keep databases, exported scans and private keys out of version control.

See the [security policy](SECURITY.md) for local data handling and private reporting guidance.

## Verification

[Optional browser checks](docs/browser-checks.md) exercise the production dashboard at desktop and phone widths using synthetic data.

GitHub Actions runs the Python suite, frontend tests and dashboard build on pushes to main and CI branches, and on pull requests targeting main. The benchmark stays local because timings depend on the machine.

From the repository root with the virtual environment active and frontend dependencies installed, run:

```bash
bash tools/check_release.sh
```

This runs backend tests, frontend tests, a TypeScript and Vite build, a local benchmark and Git checks. Run the benchmark separately with `python -m tools.benchmark_history`.

The benchmark creates temporary databases with 100, 1,000 and 10,000 synthetic scans distributed evenly across ten domains. It checks row counts and reports median and nearest-rank 95th percentile times for listing domains and fetching one domain's history. Each operation gets three warmups and 40 measured reads. Results include SQLite connection setup and Python row conversion. They exclude network handshakes, HTTP and browser rendering.
