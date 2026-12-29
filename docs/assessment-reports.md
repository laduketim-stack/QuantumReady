# Save a TLS assessment as a PDF

1. Choose **Saved scans** on the **Scan history** page. Load a saved domain and refresh its history if expiration matters.
2. Under **Report scan**, choose one scan by ID and UTC time. The newest scan is selected initially. The comparison filters and table sorting do not change the report.
3. Click **PDF preview**. If the browser blocks the new tab, allow pop-ups for your local dashboard and try again.
4. Review the report, click **Print / Save as PDF**, and select **Save as PDF** in your browser. Disable browser headers and footers to keep the PDF free of browser details. Keep the dashboard open until printing finishes.

The report is generated locally from one loaded record. It includes the scan and generation times, certificate and key exchange classifications, issuer and validity information. Expiration reflects the last history lookup. Missing or failed probe results remain unavailable. A report cannot establish current server configuration or site-wide coverage.

Preview examples, empty results, incomplete lookups and mismatched hostname edits have no export controls. **Export CSV** continues to include the complete loaded history for a domain. Both formats can include sensitive hostnames and certificate details. Store them outside your repository.

## Verify

From the project root, run `node --experimental-strip-types --test frontend/tests/report.test.mjs` and `npm --prefix frontend run build`.

For a manual check, use the README demo to collect two saved scans. Choose the older scan, then confirm its ID and UTC timestamp in the PDF. Make sure the print controls are absent from the saved file and a long issuer wraps. Switch to example data and verify the export controls disappear.
