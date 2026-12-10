# Source provenance and public packaging

The baseline is fully recovered AutoZone Mexico V8.8 and its existing command-line adaptation. The private original archive is retained unchanged. `source-manifest.json` records SHA-256 values for the source script and notebook using project-relative source paths.

Only the script's provenance comment was changed to point to public documentation. Its syntax tree and scraper behavior are unchanged. The notebook retains its original code cell with top-level await; introductory prose and machine metadata were replaced and outputs remain empty. The notebook and CLI are alternative representations of the same workflow, with different final entrypoints.

New public material includes launchers, setup/recreation instructions, dependency declarations, a header-only parts.csv, fictional example rows, and independent offline tests. The exact historical environment was unavailable, so no dependency lock was invented. Public documentation explicitly corrects overbroad historical claims about atomicity, diagnostics and store retention without silently rewriting the algorithm.

Conversation exports, historical versions, cookies, original local paths, runtime data and recovery receipts are excluded from this public package. It contains all source required for the current workflow; running it does not require that excluded material.

Development used AI coding assistance. The README attributes the user's documented requirements and decisions without claiming sole manual implementation or measured commercial outcomes.
