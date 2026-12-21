# QuantumReady

QuantumReady is a local dashboard for tracking how a website's TLS configuration changes over time. It records the certificate public key and the negotiated key exchange separately. A site can present an ECC certificate while negotiating a hybrid key exchange. A single score would hide that distinction.

## Try it locally

The demo runs a temporary TLS server on loopback and generates a certificate for `portal.test`. It uses a disposable SQLite database and trusts the test certificate only inside the demo. You do not need a public domain or a hosts file entry. Stop any existing API server on port 8000 first.

Use Ubuntu or WSL2 with Python 3.12, Node.js 24, npm and OpenSSL. Run both terminals from the repository root.

**Terminal 1** creates the Python environment and starts the local demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install fastapi uvicorn 'cryptography>=42' httpx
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
| React and TypeScript | Display risk indicators, sortable history, field comparisons and CSV downloads |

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

## Verification

From the repository root with the virtual environment active and frontend dependencies installed, run:

```bash
bash tools/check_release.sh
```

This runs backend tests, four CSV tests, a TypeScript and Vite build, a local benchmark and Git checks. Run the benchmark separately with `python -m tools.benchmark_history`.

The benchmark creates temporary databases with 100, 1,000 and 10,000 synthetic scans distributed evenly across ten domains. It checks row counts and reports median and nearest-rank 95th percentile times for listing domains and fetching one domain's history. Each operation gets three warmups and 40 measured reads. Results include SQLite connection setup and Python row conversion. They exclude network handshakes, HTTP and browser rendering.
