# Review saved domains

**Saved domains** shows the latest recorded certificate and key exchange for each hostname. Open a domain to inspect its scan history. This is a view of the local database. Refreshing recalculates expiration from the recorded dates and never starts an assessment.

![Four fictional domains with one expired certificate, one due soon, one unknown expiration and one later expiration](screenshots/inventory.jpg)

## Try it with fictional records

Follow the [local demo setup](../README.md#try-it-locally), replacing the final command in Terminal 1 with `python tools/demo.py --examples`. This starts the same disposable demo with 29 synthetic records. The default demo still starts empty. Both modes restrict new assessments to the local `portal.test` server.

1. Open **Saved domains**. The four expiration groups should each contain one domain. Select **Due soon** and search for `SOON`. The search ignores case and the counts still describe all domains.
2. Open **soon.example**. The first page contains 25 scans. **Next page** shows the oldest scan. Selecting a column heading sorts all 26 and returns to page one.
3. Expand **Scan breakdown**. The newest ten records show hybrid key exchange. All 26 include 16 older records with X25519. Table pagination leaves comparisons, reports, charts and the complete CSV independent.
4. Return to **Overview** and run an assessment of **portal.test**. Reopen **Saved domains** to see a fifth domain.

Unlike the frontend preview, these fictional rows live in the temporary database and can be exported. Their hostnames end in `.example` and their issuer is labeled fictional. Stop the demo with Ctrl+C to discard the temporary database. Downloaded copies remain on your device.

## How the view works

- **Expired** includes certificates that have reached their recorded end time. **Due soon** includes positive remaining lifetimes up to and including 30 days. **Unknown** covers missing or unreadable expiration dates. **Later** covers more than 30 days.
- The API returns one row per exact saved hostname, with the newest timestamp winning and larger scan ID breaking ties. A newer incomplete scan takes precedence over an older complete one.
- The dashboard sorts by expiration group and then date. The recorded configuration can be stale. A new assessment is required to observe a renewal.
- The database adds a hostname and time index during initialization. Older databases remain readable without that index. Opening history still loads the full domain history into memory. Only the table rendering is paginated.

For browser checks, see [Run the dashboard checks](browser-checks.md).
