# AutozoneScraper: recovered V8.8; launcher-adapted copy.
# Source and public packaging record: docs/PROVENANCE.md
# Only this provenance header and the final entry point differ.
# No live website validation has been performed.

# ==============================================================================
# --- FINAL ROBUST SCRIPT V8.8 (Autumn 2025) ---
# Storage-State Mode: persist store selection across context recycles (Fix A)
# Checkpoint Mode: save history & run CSVs after EACH part (atomic snapshot)
# Human-like pacing + fast price via price-fragment + anchored SKU/Part No.
# All regex/JS strings are raw to avoid SyntaxWarning
# ==============================================================================

import os
import csv
import re
import asyncio
import random
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

import pandas as pd
from playwright.async_api import async_playwright, TimeoutError as PWTimeoutError

# --------- USER SETTINGS ----------
INPUT_CSV            = "parts.csv"             # Columns: PartNumber[, ProductURL]
HISTORY_CSV          = "prices_history.csv"
RUN_CSV              = "prices_run.csv"
HEADLESS             = False
DELAY_RANGE_SEC      = (3, 6)                  # regular short pause between items
PRODUCTS_PER_CTX     = 20                      # context recycle cadence
WAIT_TIMEOUT_MS      = 20000
SITE_NAME            = "autozone_mx"
CURRENCY             = "MXN"
ENABLE_DIAGNOSTICS   = False                   # True -> saves tiny HTML snippets & screenshots

# --- Storage state (Fix A) ---
STORAGE_STATE_PATH   = "state.json"            # cookies/localStorage saved here

# --- Human-like pacing controls (occasional longer breaks) ---
HUMAN_STRETCH_EVERY_MIN = 6    # after ~6–10 items, take a longer pause
HUMAN_STRETCH_EVERY_MAX = 10
HUMAN_STRETCH_DELAY_SEC = (12, 22)

# --- PRICE SELECTORS (fallbacks; fast path uses price-fragment first) ---
PRICE_SELECTORS = [
    '[data-testid="price-fragment"] .az_GQb',
    '[data-testid="price-fragment"] [data-testid="cart-price-icon-deal"]',
    r'text=/^\$\s*[\d,]+\.\d{2}$/',
    r'[data-testid="product-price"] :text=/^\$\s*[\d,]+\.\d{2}$/',
    'span[class*="az_GQb"]',
    'xpath=//font[contains(text(), ".")]',
    '[data-testid="product-price"]',
    '[data-test="product-price"]',
    'div[class*="price-actual"]',
    r'text=/\$\s*[\d,.]+/'
]

# --- Title selectors (multi-try) ---
TITLE_SELECTORS = [
    '[data-test="product-title"]',
    '[data-testid="product-title"]',
    'h1[class*="title"]',
    'h1'
]

# --- Labels for tiny last-resort SKU fallback ---
SKU_LABELS = ["SKU #", "SKU", "No. de Parte", "No de Parte", "Número de parte", "Numero de parte"]

# --- Global constants ---
SEARCH_URL_TEMPLATE = "https://www.autozone.com.mx/searchresult?searchText={pn}&redirectUrl=true"
COMMON_USER_AGENT   = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"

# --- Helpers ---
def utc_now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def ensure_csv(path: str, headers: List[str]):
    # Create with headers if not exists or empty
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(headers)

def append_row(path: str, row: Dict[str, Any], headers: List[str]):
    write_header = not os.path.exists(path) or os.path.getsize(path) == 0
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        if write_header:
            writer.writeheader()
        writer.writerow(row)

def write_csv_atomic(path: str, headers: List[str], rows: List[Dict[str, Any]]):
    """Write CSV atomically so partial writes won't corrupt file if interrupted."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
    # Atomic replace (best-effort on Windows too)
    try:
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(path):
            os.remove(path)
        os.rename(tmp_path, path)

def _clean_text(s: Optional[str]) -> str:
    if not s:
        return ""
    return s.replace("\xa0", " ").replace("\u200b", "").strip()

def extract_price_token(text: Optional[str]) -> Optional[str]:
    """Return a clean '$###.##' token from any surrounding sentence."""
    if not text:
        return None
    m = re.search(r'\$\s*[\d,]+\.\d{2}', text)  # raw regex to avoid SyntaxWarning
    if not m:
        return None
    return m.group(0).replace(' ', '')

def parse_price(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    cleaned = text.replace('\xa0', ' ').strip()
    m = re.search(r'[\d,]+\.\d{2}', cleaned)
    if not m:
        return None
    try:
        return float(m.group(0).replace(',', ''))
    except (ValueError, TypeError):
        return None

def looks_like_sku(s: str) -> bool:
    if not s:
        return False
    s = s.strip().upper()
    if "$" in s:
        return False
    return bool(re.fullmatch(r'[A-Z0-9][A-Z0-9\-]{2,24}', s))

async def first_text(page, selectors: List[str], timeout_each: int = 1700) -> Optional[str]:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            await loc.wait_for(state="attached", timeout=timeout_each)
            try:
                await loc.wait_for(state="visible", timeout=700)
            except PWTimeoutError:
                pass
            txt = (await loc.inner_text()).strip()
            if txt:
                return txt
        except PWTimeoutError:
            continue
        except Exception:
            continue
    return None

def build_price_from_fragment_text(sign_text: str, value_text: str) -> Optional[str]:
    sign = _clean_text(sign_text) or "$"
    value = _clean_text(value_text)
    if not value:
        return None
    token = f"{sign}{value}".replace(" ", "")
    m = re.search(r"^\$\d[\d,]*\.\d{2}$", token)  # raw regex to avoid SyntaxWarning
    return m.group(0) if m else None


class AutozoneMXScraperAsync:
    def __init__(self, headless=True, products_per_ctx=15):
        self.headless = headless
        self.products_per_ctx = products_per_ctx
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._products_seen = 0
        self.store_name: Optional[str] = "Not Set"

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
        )
        await self._create_new_context()
        print("\n" + "="*80 + "\nManual step: select your store in the opened browser window.\nWaiting 30s...\n" + "="*80 + "\n")
        await self._page.goto("https://www.autozone.com.mx/", wait_until="domcontentloaded", timeout=60000)
        await self._accept_cookies()
        await asyncio.sleep(30)  # DO NOT TOUCH: first 30s manual store selection
        await self._read_store_name()
        # --- Save cookies & localStorage so future contexts keep the same store ---
        try:
            await self._context.storage_state(path=STORAGE_STATE_PATH)
        except Exception:
            pass
        print(f"--> Store set to: {self.store_name}")

    async def stop(self):
        print("\nClosing browser and cleaning up...")
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def _create_new_context(self):
        if self._context:
            await self._context.close()
        # --- Load saved storage state if available ---
        storage = STORAGE_STATE_PATH if os.path.exists(STORAGE_STATE_PATH) else None
        self._context = await self._browser.new_context(
            user_agent=COMMON_USER_AGENT,
            viewport={"width": 1440, "height": 900},
            locale="es-MX",
            timezone_id="America/Mexico_City",
            ignore_https_errors=True,
            storage_state=storage
        )
        self._page = await self._context.new_page()
        await self._page.evaluate("() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); }")

    async def _recycle_context_if_needed(self):
        self._products_seen += 1
        if self._products_seen > 0 and self._products_seen % self.products_per_ctx == 0:
            print(f"--- Recycling browser context after {self._products_seen} products ---")
            await self._create_new_context()
            await self._page.goto("https://www.autozone.com.mx/", wait_until="domcontentloaded")

    async def _accept_cookies(self):
        try:
            btn = self._page.get_by_role("button", name="Aceptar", exact=False).first
            try:
                await btn.wait_for(state="visible", timeout=2500)
                await btn.click(timeout=2500)
                await asyncio.sleep(0.4)
                return
            except PWTimeoutError:
                pass
            btn2 = self._page.locator('button:has-text("Aceptar")').first
            await btn2.wait_for(state="visible", timeout=1800)
            await btn2.click(timeout=1800)
            await asyncio.sleep(0.4)
        except PWTimeoutError:
            pass
        except Exception:
            pass

    async def _read_store_name(self):
        candidates = [
            '[data-test*="store"]',
            '[data-testid*="store"]',
            'header:has-text("Tienda")',
            'text=/Tienda|Almac[eé]n/i'
        ]
        for sel in candidates:
            try:
                el = self._page.locator(sel).first
                await el.wait_for(state="attached", timeout=1400)
                txt = (await el.inner_text()).strip()
                m = re.search(r'(?:Tienda|Almac[eé]n)\s*(.*)', txt, re.IGNORECASE)
                final_text = m.group(1).strip() if m else txt
                if final_text and len(final_text) > 3:
                    self.store_name = final_text
                    return
            except PWTimeoutError:
                continue
            except Exception:
                continue
        self.store_name = "MANUAL_SET (Unconfirmed)"

    async def go_to_product_page(self, part_number: str, url: Optional[str]):
        await self._recycle_context_if_needed()
        target_url = url if url else SEARCH_URL_TEMPLATE.format(pn=part_number)
        print(f"--> Navigating to: {target_url}")
        await self._page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
        await self._accept_cookies()

        if "/p/" not in self._page.url:
            print("    Not on product page. Using on-site search flow...")
            await self._page.goto("https://www.autozone.com.mx/", wait_until="load", timeout=60000)
            search_box = self._page.get_by_placeholder("Buscar producto, marca o pieza")
            await search_box.fill(part_number or "")
            await search_box.press("Enter")
            try:
                await self._page.wait_for_url("**/p/**", timeout=7000)
            except PWTimeoutError:
                first_product = self._page.locator('a[href*="/p/"]').first
                await first_product.wait_for(state="visible", timeout=9000)
                await first_product.click()
                await self._page.wait_for_url("**/p/**", timeout=12000)

        # Give XHR a moment to settle; small scroll helps lazy render
        try:
            await self._page.wait_for_load_state("networkidle", timeout=3000)
        except PWTimeoutError:
            pass
        await self._page.evaluate("window.scrollBy(0, 250)")
        await asyncio.sleep(random.uniform(0.25, 0.6))  # micro human think time
        print("    -> On product page.")
        await self._page.wait_for_timeout(900)

    async def extract_product_data(self) -> Dict[str, Any]:
        # Title
        itemtitle = await first_text(self._page, TITLE_SELECTORS, timeout_each=1700)

        # ====================== SKU (anchored) ======================
        sku = None
        try:
            sku_parent = self._page.get_by_test_id("product-sku-number")
            if await sku_parent.count() == 0:
                raise RuntimeError("product-sku-number not in DOM")
            sp = sku_parent.first
            await sp.wait_for(state="visible", timeout=3200)
            value_node = sp.locator(".az_tXb").first
            await value_node.wait_for(state="attached", timeout=1800)
            vn_child = value_node.locator(":is(font,span,strong)").first
            cand = (await vn_child.text_content()) if await vn_child.count() > 0 else (await value_node.text_content())
            cand = _clean_text(cand)
            if looks_like_sku(cand):
                sku = cand
                print("    - SKU via data-testid=product-sku-number → .az_tXb")
            else:
                print(f"    - SKU candidate rejected (shape): '{cand}'")
        except Exception as e:
            print(f"    - SKU parent lookup failed: {type(e).__name__}: {e}")

        # ====================== Part No. (separate) ======================
        part_no = None
        try:
            pn_parent = self._page.get_by_test_id("partNumber-container")
            if await pn_parent.count() > 0:
                pp = pn_parent.first
                await pp.wait_for(state="visible", timeout=2000)
                pn_value = pp.locator(".az_tXb").first
                await pn_value.wait_for(state="attached", timeout=1500)
                pn_child = pn_value.locator(":is(font,span,strong)").first
                pn_cand = (await pn_child.text_content()) if await pn_child.count() > 0 else (await pn_value.text_content())
                pn_cand = _clean_text(pn_cand)
                if re.fullmatch(r'[A-Z0-9][A-Z0-9\-]{1,32}', pn_cand, re.I):
                    part_no = pn_cand
                    print("    - Part No. via data-testid=partNumber-container")
        except Exception:
            pass

        # ====================== (LAST resort) small-scoped SKU regex ======================
        if not sku:
            try:
                wrapper = self._page.locator('div.az_lcb').first
                await wrapper.wait_for(state="attached", timeout=700)
                txt = await wrapper.inner_text()
                m = re.search(
                    r'(?:SKU\s*#?|No\.?\s*de\s*Parte)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-]{2,24})',
                    txt, re.I
                )
                if m and looks_like_sku(m.group(1)):
                    sku = m.group(1).upper()
                    print("    - SKU from wrapper regex fallback")
            except Exception:
                pass

        # ====================== PRICE (fast & precise) ======================
        price_raw = None

        # 1) Anchor to price-fragment and read child parts; use text_content() for aria-hidden nodes
        try:
            frag = self._page.get_by_test_id("price-fragment").first
            await frag.wait_for(state="visible", timeout=2500)
            sign_node = frag.locator('[data-testid="cart-price-icon-deal"]').first
            value_node = frag.locator('.az_GQb, .az_-u').first
            await sign_node.wait_for(state="attached", timeout=1200)
            await value_node.wait_for(state="attached", timeout=1200)
            await asyncio.sleep(random.uniform(0.08, 0.18))  # tiny settle
            sign_text = await sign_node.text_content() or "$"
            value_text = await value_node.text_content() or ""
            token = build_price_from_fragment_text(sign_text, value_text)
            if token:
                price_raw = token
                print("    - Price via data-testid=price-fragment (fast path)")
        except Exception:
            pass

        # 2) Fast body token (short wait) if fragment missed
        if not price_raw:
            try:
                await self._page.wait_for_function(
                    r"""() => /\$\s*[\d,]+\.\d{2}/.test(document.body.innerText)""",
                    timeout=1500
                )
                body_text = (await self._page.locator('body').inner_text()).replace('\xa0',' ')
                token = extract_price_token(body_text)
                if token:
                    price_raw = token
                    print("    - Price via early body token")
            except Exception:
                pass

        # 3) Short-timeout fallbacks
        if not price_raw:
            for selector in PRICE_SELECTORS:
                try:
                    el = self._page.locator(selector).first
                    await el.wait_for(state='attached', timeout=1200)
                    try:
                        await el.scroll_into_view_if_needed(timeout=600)
                    except Exception:
                        pass
                    txt = (await el.text_content()) or ""
                    token = extract_price_token(_clean_text(txt))
                    if token:
                        price_raw = token
                        print(f"    - Price via: {selector}")
                        break
                except Exception:
                    continue

        if not price_raw:
            print("    ❌ No price found on page.")

        return {
            "itemtitle": itemtitle.strip() if itemtitle else None,
            "sku": sku,
            "part_no": part_no,
            "price_raw": price_raw,                    # "$###.##"
            "price_numeric": parse_price(price_raw),   # 1234.56
            "product_url": self._page.url
        }


async def main():
    if not os.path.exists(INPUT_CSV):
        pd.DataFrame([{"PartNumber": "D96884"}]).to_csv(INPUT_CSV, index=False)

    headers = [
        "ts_utc", "site", "store_name", "currency",
        "itemtitle", "sku", "part_no", "part_number",
        "price_raw", "price_numeric", "product_url"
    ]
    ensure_csv(HISTORY_CSV, headers)
    ensure_csv(RUN_CSV, headers)

    df = pd.read_csv(INPUT_CSV, dtype=str).fillna('')
    scraper = AutozoneMXScraperAsync(headless=HEADLESS, products_per_ctx=PRODUCTS_PER_CTX)
    run_results: List[Dict[str, Any]] = []

    # human-like stretch bookkeeping
    items_since_stretch = 0
    stretch_threshold = random.randint(HUMAN_STRETCH_EVERY_MIN, HUMAN_STRETCH_EVERY_MAX)

    try:
        await scraper.start()
        for index, row in df.iterrows():
            part_number = row.get("PartNumber")
            url = row.get("ProductURL")
            target_id = part_number or url
            if not target_id:
                print(f"Skipping row {index+1}: No PartNumber or ProductURL found.")
                continue

            print("-" * 50 + f"\nProcessing {index + 1}/{len(df)}: '{target_id}'")
            record = {h: None for h in headers}
            record.update({
                "ts_utc": utc_now_iso(),
                "site": SITE_NAME,
                "part_number": part_number,
                "currency": CURRENCY
            })

            try:
                await scraper.go_to_product_page(part_number=part_number, url=url)
                product_data = await scraper.extract_product_data()
                record.update(product_data)
                record["store_name"] = scraper.store_name

                # --- Refresh storage state periodically (keeps store fresh) ---
                try:
                    await scraper._context.storage_state(path=STORAGE_STATE_PATH)
                except Exception:
                    pass

                if record["price_raw"]:
                    print(f"    ✅ Price: {record['price_raw']} | Title: {record['itemtitle']} | SKU: {record['sku']} | PartNo: {record['part_no']}")
                else:
                    print("    ❌ Final price extraction failed.")
            except Exception as e:
                print(f"    ❌ FATAL ERROR processing {target_id}: {type(e).__name__} - {e}")
                record["price_raw"] = f"ERROR: {type(e).__name__}"

            # ---- Persist this record immediately ----
            run_results.append(record)
            append_row(HISTORY_CSV, record, headers)              # append to history per item
            write_csv_atomic(RUN_CSV, headers, run_results)       # rewrite run snapshot per item (atomic)

            # ---- Human-like pacing: short pause every item ----
            delay = random.uniform(*DELAY_RANGE_SEC)
            print(f"    -> Pausing for {delay:.1f} seconds...")
            await asyncio.sleep(delay)

            # ---- Occasional longer "stretch" break ----
            items_since_stretch += 1
            if items_since_stretch >= stretch_threshold:
                stretch = random.uniform(*HUMAN_STRETCH_DELAY_SEC)
                print(f"    -> Taking a short break for {stretch:.1f} seconds...")
                await asyncio.sleep(stretch)
                items_since_stretch = 0
                stretch_threshold = random.randint(HUMAN_STRETCH_EVERY_MIN, HUMAN_STRETCH_EVERY_MAX)

    finally:
        await scraper.stop()
        # Final write (idempotent; ensures last snapshot is there)
        write_csv_atomic(RUN_CSV, headers, run_results)
        print(f"\nScraping complete. {len(run_results)} rows written to {RUN_CSV}.")

# --- Run ---
if __name__ == '__main__':
    asyncio.run(main())
