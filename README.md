# AutoZone Mexico Store-Based Price Scraping

Python browser scraper for AutoZone Mexico product and pricing data. Accepts part numbers or product URLs and saves observations with product identifiers and recorded store context.

## Input and output

Input is a CSV with a `PartNumber` column and an optional `ProductURL` column. The browser allows 30 seconds for manual store selection before processing the list.

Records contain the requested number, page part number, retailer SKU (stock-keeping unit), title, source URL, store label, UTC timestamp, and price as text and a numeric value. The currency label is fixed to MXN.

- `prices_history.csv`: appends attempted observations across runs.
- `prices_run.csv`: the current run's accumulated results.

Requested numbers, manufacturer part numbers, and retailer SKUs remain separate. Handled navigation failures are also represented in the output.

## Implementation

The scraper opens a supplied product URL or searches for the requested number, extracts fields from the rendered page, and saves after each input. Browser cookies and local storage are saved to `state.json` and loaded when the browser context is periodically replaced.

The store label is cached. Search navigation can select the first result, and fallback extraction can select unrelated text; the detailed behavior is documented below.

| Technology | Use |
|---|---|
| Python / asyncio | Sequential collection workflow |
| Playwright / Chromium | Page navigation and browser state |
| pandas | Input reading |
| Python CSV tools | History appends and run snapshots |
| JupyterLab | Notebook interface |

## My work

I defined the store-selection step and output fields, kept the product identifiers separate, and refined price extraction, saving, and browser-state handling. Development used AI coding assistance.

## Verification

The repository contains the complete V8.8 script and matching notebook. Recorded validation includes 12 passing offline tests covering selected extraction, saving, error-handling, and state-management functions with controlled browser substitutes. These checks do not establish current live-site compatibility or selected-store retention.

## References

- [Python source](autozone_scraper.py) and [notebook](AutozoneScraper_V8_8.ipynb)
- [Validation evidence](docs/VALIDATION.md)
- [Implementation behavior and review points](docs/RECREATE.md#limitations-and-future-review)
- [Source provenance and public adaptations](docs/PROVENANCE.md)
- [Five-scraper project overview](https://kuvelet.github.io/portfolio/scraping/)
