# Recreate AutozoneScraper on another computer

The complete V8.8 source, notebook, launchers, dependency declarations, configuration reference, fictional examples and offline tests are included. No other project or recovery archive is required.

## Environment and installation

Use a supported Python 3.11+ installation. Source syntax and isolated offline tests were checked with Python 3.14.5; browser integration and dependency installation were not exercised during packaging. The original project recorded no package versions. `requirements.txt` therefore declares pandas and Playwright without invented pins. `requirements-notebook.txt` adds JupyterLab and ipykernel. Resolve them on the destination computer, validate them, and save `pip freeze` with the Python/OS/browser versions for that environment.

Windows, from the repository root:

```powershell
.\setup.ps1 -Notebook
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

This creates `.venv`, installs the chosen requirements and Playwright Chromium, and does not run the scraper. If script policy blocks setup, perform the equivalent commands in an allowed terminal:

```text
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-notebook.txt
.venv\Scripts\python.exe -m playwright install chromium
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` for the pip, Playwright and launch commands. Linux may additionally need Playwright's documented system libraries; use the official installation guidance for the chosen distribution. These OS installation paths have not been tested here. The browser binary must match the installed Playwright release; a copied Windows .venv or Chromium cache is not a portable setup.

## Input and configuration

Root `parts.csv` contains only `PartNumber,ProductURL`. Populate the first column with intended identifiers; the optional second column may contain a direct AutoZone Mexico product URL. Rows with both values blank are skipped. `examples/parts.example.csv` uses fictional identifiers and is only a format example. No credentials or company dataset are required by the code.

For private input, keep the tracked `parts.csv` header-only and use an ignored `parts.local.csv` file, updating `INPUT_CSV` in the entrypoint you run. An already tracked file is not protected by `.gitignore`, so do not stage a populated template.

Edit settings at the top of the script or notebook. The JSON under `examples/` is a reference, not an automatically loaded configuration file. Settings include input/output paths, `HEADLESS=False`, timeout, pacing and `PRODUCTS_PER_CTX=20`. Leave the browser visible for the manual store step. Notebook and script settings are separate copies. Launchers establish the repository as the working directory.

## Open or run

`open-jupyter.cmd` opens Jupyter on Windows without running cells. The portable command is the environment's Python followed by `tools/launch.py notebook`. Choose the environment kernel and review configuration/input before executing the notebook's code cell, which ends with `await main()`.

`run.ps1` or the environment's Python followed by `tools/launch.py scrape` deliberately starts the live browser workflow. The first store-selection window lasts 30 seconds. Even header-only input still starts the browser before the empty loop. If parts.csv is absent, preserved source creates a sample D96884 row and runs it; keep the header-only template and review input before executing.

The script uses `asyncio.run(main())`; run it as a script rather than importing and invoking it inside an already running notebook event loop. The notebook already provides the appropriate top-level await form.

## Files and state

`prices_history.csv` appends attempted records. `prices_run.csv` is the current run's accumulated snapshot. Columns are UTC timestamp, site, store_name, currency, itemtitle, sku, part_no, requested part_number, price_raw, price_numeric and product_url. The currency label is fixed MXN, not dynamically detected.

`state.json` holds cookies/local storage, saved after store selection and refreshed after normal extraction returns. New browser contexts load it. Keep it local and select the store again on a new computer; it is not a project dependency or a credential to distribute. Use a fresh state file when troubleshooting stale store selection, after preserving anything the user needs.

## Limitations and future review

The first product result can be unrelated to the input. Broad text fallbacks can pick the wrong price or confuse SKU with a part number. Saved state does not prove store retention; the store label is not revalidated each record. Exceptions during state refresh are swallowed.

History/run writes are separate; the temporary-file replacement helper falls back to deleting then renaming. There is no restart resume, deduplication or schema migration. A cleanup exception can prevent the final snapshot. `ENABLE_DIAGNOSTICS` is retained but unused in this version. Source comments claiming atomic saving or diagnostics should not be taken as verified guarantees.

Historical Chromium launch flags disable sandboxing, mask the automation property, and ignore HTTPS errors. They are preserved source behavior, not necessary project recommendations; hardening would be a separate explicit change. Random waits are pacing, not proof of resistance to blocking.

Offline tests can run with Python's standard library alone. They execute selected actual-source functions/classes with fakes instead of importing Playwright or contacting a site. Use current official Playwright documentation for OS support, then a separately authorized small live test before claiming current website compatibility.
