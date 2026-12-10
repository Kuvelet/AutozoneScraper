# AutozoneScraper continuation guide

Read README.md, PROJECT_CONTEXT.json and docs/RECREATE.md, docs/PROVENANCE.md, docs/VALIDATION.md. This public project is self-contained and requires no earlier chat or sibling scraper repository.

Baseline: full AutoZone Mexico V8.8. autozone_scraper.py has the existing asyncio.run(main()) CLI entrypoint. AutozoneScraper_V8_8.ipynb retains the original top-level await main(). Notebook code cells and CLI implementation must remain consistent when making changes; notebook configuration does not import script constants.

Keep the documented 30-second manual store-selection pause, separate requested/page/SKU identifiers, per-input history append and run snapshot, and saved browser state across context recycling unless the current user requests a change. Original source versions remain in the owner's private archive; do not describe newly written fixes as recovered code.

Historical dependency versions are unknown. Read the recreation guide, install dependencies only when authorized by the current request, and record a tested environment before claiming reproducibility. Offline tests use selected source nodes and fake browser objects; they do not establish current selectors or Playwright integration.

Known limitations are intentional documented baseline behavior: broad price/identifier fallbacks, first-result selection without matching, cached store label, swallowed state-write errors, nontransactional CSV writes, unsafe replacement fallback, no resume/schema migration, inert diagnostics flag. Do not quietly fix these while repackaging. The retained original browser flags disable Chromium sandboxing and ignore HTTPS errors; assess them explicitly in a future hardening task.

Never commit state.json, live outputs, private part lists, diagnostics, credentials or .venv. They are machine/run-specific. The root parts.csv is a tracked header-only template; populate it locally before a deliberate live run. Do not scrape or execute notebook cells just because opening the project.

For private inputs, keep parts.csv header-only, use ignored parts.local.csv and change INPUT_CSV instead. Git ignore rules do not protect the already tracked template; review staged content.

README is a professional project story, with no detailed installation walkthrough. Recreation commands belong in docs/RECREATE.md. Public claims must be evidence-based, and proposed public copy is reviewed before publication when continuing this release task.
