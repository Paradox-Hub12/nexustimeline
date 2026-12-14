# O5 — Private Search Console operating procedure
14 December 2026. No actual export was retrieved in this development session. No traffic results inferred from synthetic fixtures.

## Collect
Open Search Console > Search results. Select the Nexus Timeline property and search type Web. Choose a finalized 28-day date range (data usually delayed 2–3 days), with no filters unless documented. Export Excel or CSV ZIP. Repeat for the preceding equal-length non-overlapping range. Keep the two exports separate. Do not use the UI comparison export, whose column structure differs. Use English headers. Save outside docs and do not commit exports, queries or generated reports to the public repo.

## Run (from repository root)
For Excel install openpyxl locally; CSV directories and ZIP use standard library only.
```
python scripts/analyze_search_console.py current.xlsx --start YYYY-MM-DD --end YYYY-MM-DD --property sc-domain:nexustimeline.com --search-type web --previous previous.xlsx --previous-start YYYY-MM-DD --previous-end YYYY-MM-DD --out private-seo-results/report.json
```
Use exact verified dates; specify matching filters via --filters. The tool reports each dimension separately, recomputes CTR by clicks/impressions, weights positions by impressions, flags low CTR against the site's own position band only when five eligible rows exist, highlights 11–20 position content review candidates, and flags URLs not in current sitemap for investigation. It does not equate absence with zero, claim causality, or join separate query and page exports. Only a combined Query/Page table can flag overlapping landing pages; overlap alone is not evidence of cannibalization. UI exports may omit rows; compare chart/date totals separately, not sum dimensions. API integration optional after explicit user authorization; no secrets in Git.

## Review cadence and decisions
Weekly check clicks, impressions, CTR, position and top changes; use finalized equal-length windows and annotate Doomsday release/marketing seasonality. For top impressions with weak CTR, inspect the actual search results and whether title/description fit intent; rewrite only if useful. Positions 11–20: compare content usefulness and add genuine context. Investigate indexing separately via Pages report, URL Inspection, Sitemaps and Core Web Vitals; the sitemap is not index evidence. Separate Web/Image/Discover results. Save a private change log with URL, evidence, action, deployment date, baseline window and follow-up window. No automatic edits based solely on score.

## Current source references
- https://support.google.com/webmasters/answer/12919797
- https://support.google.com/webmasters/answer/17011364
- https://developers.google.com/search/docs/monitor-debug/google-analytics-search-console
- https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops
- https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data
- https://developers.google.com/search/blog/2022/10/performance-data-deep-dive

## Search visibility incident triage
If a private export shows an abrupt, sustained ranking and impressions loss, pause broad expansion until diagnosis. Record the first affected date and equal-length before/after periods locally. Review Search Console Manual Actions, Security Issues, Page indexing, Crawl stats, property scope and URL Inspection (live and indexed); compare declared and Google-selected canonicals, HTTP/HTTPS redirects, robots and historical hosting/DNS changes. Compare against Google's Search Status Dashboard. Inspect actual priority pages and verify redirects from representative old URLs. Do not assume a penalty or migration fault from a chart alone. Maintain a private incident log and avoid mass URL/title changes until evidence supports them. See https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops and https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes.

Zero-impression days may have blank position and CTR; treat these as undefined rather than inventing a ranking. A blank position with positive impressions remains invalid. Do not publish the user's private export or its figures in the repository.
