# AutoZone Mexico Store-Based Price Collection

Collect product prices from AutoZone Mexico while keeping the selected store, retailer SKU, manufacturer part number, and requested identifier visible in the output.

## The business problem

A retailer's price is useful only when its context is clear. Store selection can affect what the page displays, and a retailer's stock-keeping unit (SKU) is not necessarily the manufacturer's part number. Mixing those identifiers or losing the selected store between browser sessions makes a collected price harder to interpret.

This project addresses those details in an input-driven collection workflow for AutoZone Mexico.

## What I built

A Python browser-automation scraper that accepts part numbers or direct product URLs, gives the user time to choose a store, and collects a product title, separate identifiers, and price fields. Each observation includes the store label, source URL, UTC timestamp, and an MXN currency label.

| Field | Fictional example | Meaning |
|---|---|---|
| Requested part | DEMO-100 | The input being researched |
| Retailer SKU | DEMO-SKU-1 | AutoZone's listing identifier |
| Page part number | DEMO-MFG-1 | The part number shown on the product page |
| Store / price | Example store / MXN 249.00 | Recorded context for the observation |

These are illustrative values. [Full output example](examples/output.example.csv).

## How it works

1. Read part numbers and optional product URLs from a CSV.
2. Open Chromium and wait 30 seconds for manual store selection.
3. Save browser storage state so replacement browser contexts can reload it.
4. Visit each target and extract the title, SKU, part number, and price.
5. Append each attempted record to history and refresh the current-run CSV.

Browser contexts are recycled periodically. The saved state carries cookies and local storage into the new context; a best-effort refresh follows extraction. This helps retain store context, but the code does not independently verify that every later page still uses the intended store.

## Technologies and design

| Technology | Role |
|---|---|
| Python and asyncio | Coordinate a sequential browser workflow |
| Playwright / Chromium | Interact with the rendered site and manage browser contexts |
| pandas | Read input identifiers as strings |
| Python CSV tools | Append history and replace the current-run snapshot |
| JupyterLab | Inspect and execute the complete notebook workflow |

```mermaid
flowchart LR
    A[Input CSV] --> B[Browser and store selection]
    B --> C[Product navigation]
    C --> D[Identifier and price extraction]
    D --> E[History and run CSVs]
    B <--> F[Local browser state]
```

The extraction first targets specific page elements and then tries broader fallbacks. Saving after each input limits unsaved progress, while retaining separate identifier columns makes later review possible.

## My contribution

I specified the store-selection workflow and refined the requirements through development with AI coding assistance. My decisions included keeping the initial 30-second manual step, separating the input part number from the page identifiers, cleaning the price token, saving after each part, and preserving store state when browser contexts are recycled.

## Why it matters

The output connects a price observation to the product page and recorded store context. It provides a structured starting point for price research and later comparison. The repository does not implement automatic price-change reporting, validated cross-retailer matching, or measured business savings.

## Current status and limitations

This is the complete V8.8 implementation with script and notebook entrypoints. Offline checks cover selected parsing, persistence, and state-management behavior; the current AutoZone website and a fresh browser installation have not been validated during this preparation.

Selecting the first search result does not prove that it matches the requested part. Broad price and SKU fallbacks can choose unrelated values, and the store label is cached. The two output files are not transactional. Checkpoint saving does not implement restart/resume or deduplication. Historical comments about atomic saving and diagnostics are broader than the actual behavior; the retained diagnostics flag does not create diagnostic files.

[Validation evidence](docs/VALIDATION.md), [source provenance](docs/PROVENANCE.md), and [recreation documentation](docs/RECREATE.md) provide the technical detail behind this case study.
