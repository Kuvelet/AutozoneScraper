# AutoZone Mexico Store-Based Price Scraping

**A browser-automation workflow that collects AutoZone Mexico prices together with the product identifiers, source page, and selected-store context needed to interpret them.**

I built this project to turn a list of parts into structured observations, combining manual store selection with automated product navigation, extraction, and saving.

## The business problem

Parts pricing research involves more than finding a currency amount. The researcher needs to know which product was opened, which identifier belongs to the retailer, and which store was selected. Those details become harder to track when working through a list in a browser.

A **SKU, or stock-keeping unit**, identifies a retailer's listing. It can differ from the manufacturer's part number and from the search input. Preserving those fields separately makes the resulting data easier to examine and compare.

## What I built

The Python scraper accepts part numbers or direct product URLs. It opens AutoZone Mexico in a visible browser, allows 30 seconds for store selection, and works through the input list.

Each observation records the product title, retailer SKU, page part number, requested number, source URL, store label, UTC timestamp, and price. The price is retained as text and a numeric value, with an MXN currency label for the Mexico workflow.

When a search leads to a different retailer SKU, both identifiers remain available alongside the source link.

## How it works

1. **Establish store context.** Open the site, allow manual store selection, read the store label, and save cookies and local storage.
2. **Find the product.** Visit the supplied URL or search for the requested number, then open a product page.
3. **Read the rendered page.** Extract the title, SKU, part number, and price using targeted page elements with fallback searches.
4. **Save each attempted observation.** Append its record to history and refresh the current-run CSV. Handled navigation errors remain represented in the output.
5. **Continue with saved state.** Periodically replace the browser context and load its saved state, refreshing that state after normal extraction.

## Technologies and system design

| Technology | Role |
|---|---|
| Python and asyncio | Coordinate the sequential browser workflow |
| Playwright and Chromium | Navigate rendered pages and manage browser state |
| pandas | Read input identifiers as text |
| Python CSV tools | Append history and update the run snapshot |
| JupyterLab | Provide a notebook interface to the same implementation |

The main path is **input list → store selection → product navigation → extraction → history and run CSVs**. Saved browser state connects the initial store-selection step to replacement browser contexts.

## My contribution

I defined the store-aware collection requirements and refined them through development with AI coding assistance. My decisions included preserving the manual store step, keeping the three product identifiers separate, cleaning the price token, saving after every input, and retaining browser state across context replacement. These choices keep the collected records understandable.

## Why it matters

The CSV connects a price to its product page and recorded store context. It gives a researcher a consistent way to review a list of parts without assembling the fields separately afterward. The retained identifiers and source links support investigation of questionable results before pricing analysis.

## Current scope

This repository preserves the complete **V8.8** script and notebook, with documentation and **12 passing offline tests**. The tests exercise selected source functions for extraction, saving, error handling, and state management using controlled substitutes for the browser.

Product and store context still require review: navigation can select the first search result, fallback extraction can select unrelated text, and the store label is cached. The offline checks characterize these behaviors; current live-site operation has not been revalidated. Supporting notes retain the detailed findings.

## Technical review

- [Browser workflow and extraction](autozone_scraper.py) and [notebook](AutozoneScraper_V8_8.ipynb)
- [Validation evidence](docs/VALIDATION.md) and [implementation review points](docs/RECREATE.md#limitations-and-future-review)
- [Source provenance and public adaptations](docs/PROVENANCE.md)
- [The five-site collection project](https://kuvelet.github.io/portfolio/scraping/)
