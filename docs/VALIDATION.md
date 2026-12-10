# Validation evidence

Public package preparation: December 10, 2026, Windows Python 3.14.5. No dependency installation, browser launch or live AutoZone request was performed.

The public suite passes **12 offline tests** using Python's standard library. It compiles selected definitions directly from the actual script, excluding third-party imports and the live entrypoint. Fake table/browser/context objects exercise the runner and state-management methods; sockets are blocked after the event loop's internal Windows loopback pair is established.

Checks cover price fragments and broad fallback behavior, SKU shape validation, history appends, snapshot replacement and delete/rename fallback, loading saved state, context recycling, missing-price records, handled navigation failures, duplicate/blank inputs, and swallowed state-save failures. No fake result is presented as a real browser observation.

Command: `python -m unittest discover -s tests -v`. Playwright, pandas and Chromium are not needed for these isolated tests. The test doubles do not validate their APIs, rendered DOM behavior, selected-store retention, browser installation or current website compatibility.

The complete script and notebook are syntax-checked separately, with top-level await enabled for the notebook. Their common implementation remains unchanged from the V8.8 baseline. Historical claims of robust/atomic behavior are not upgraded into runtime guarantees. The original package versions were not recorded, so a new environment still needs an authorized installation and validation before it can be labeled tested.
