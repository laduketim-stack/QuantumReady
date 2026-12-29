# Scan breakdown

Open **Scan history**, load one saved hostname and expand **Scan breakdown**.
The two bar charts show how often each certificate and key exchange classification
appears in the loaded history. Each bar has an exact count and a shared denominator.
Keyboard users can open the panel with Enter or Space and tab to the range selector.

- The default range includes every loaded scan. For histories longer than ten scans,
  choose **Latest 10 scans** to narrow both charts to the most recent observations.
  Times are UTC. Changing the range leaves comparisons, table sorting and exports alone.
- **Unknown** includes unrecognized or unclassified risk values. **Not recorded**
  means a risk field is empty, for example when only the certificate probe succeeded.
  Both categories count toward the total.
- Each observation has equal weight. These counts describe recorded connections.
  They cannot establish time coverage, count unique certificates or determine what
  every client would negotiate.
- In development, choose **Example · Compare scans** to see one classical and one
  hybrid exchange alongside two identical certificate classifications. The heading
  identifies the example data. Saved records stay separate.

Run the aggregation tests from the repository root with
`node --experimental-strip-types --test frontend/tests/historyAnalytics.test.mjs`.
