# Certificate expiration alerts

From the repository root, run a single check against the local scan history.

```bash
python -m tools.expiration_alerts
```

To keep checking every five minutes, leave this command running in a terminal.

```bash
python -m tools.expiration_alerts --watch 300
```

Watch mode prints the first report and then prints a new report only when the output changes. Use Ctrl+C to stop. The interval accepts whole seconds from 1 through 86400. Add `--database PATH` to read another existing QuantumReady database. The default is `data/quantumready.db`.

The tool opens SQLite read-only and makes no network requests. It checks the latest saved scan for each hostname, using the highest scan ID to break timestamp ties. A renewal becomes visible only after you save a fresh scan. Reports contain hostnames, so review them before sharing.

The same UTC rules as the dashboard apply. Expired certificates, certificates with less than 24 hours remaining, and certificates with 1 to 30 days remaining (inclusive, measured before rounding) appear in the report. Missing or invalid dates appear as unknown. Certificates with more than 30 days remaining are omitted.

A successful check returns exit code 0 even when warnings exist. A missing or unreadable database stops the command with code 1. Invalid arguments return code 2.
