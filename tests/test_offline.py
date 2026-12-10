"""Execute actual source definitions with stdlib/fake browser dependencies.

No Playwright import, browser, package install or network request is needed.
This is isolated behavior validation, not a browser integration test.
"""
from pathlib import Path
import ast
import asyncio
import contextlib
import csv
import io
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / 'autozone_scraper.py'
tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
nodes = [node for node in tree.body if not (
    isinstance(node, ast.Import) and any(a.name == 'pandas' for a in node.names)
    or isinstance(node, ast.ImportFrom) and node.module == 'playwright.async_api'
    or isinstance(node, ast.If))]
ns = {'__name__':'offline_source', 'PWTimeoutError':TimeoutError}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'), ns)

class FakeTable:
    def __init__(self, rows):
        self.rows = rows
    def fillna(self, value):
        return self
    def __len__(self):
        return len(self.rows)
    def iterrows(self):
        return iter(enumerate(self.rows))

class OfflineTests(unittest.TestCase):
    def setUp(self):
        # Windows creates a loopback socket pair for its event loop. Establish
        # it before blocking connections, then use the same loop for each test.
        self.loop = asyncio.new_event_loop()
        self.addCleanup(self.loop.close)
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for method in ['connect','connect_ex']:
            self.stack.enter_context(patch.object(socket.socket, method, side_effect=AssertionError('Offline only')))
        self.stack.enter_context(patch.object(socket, 'create_connection', side_effect=AssertionError('Offline only')))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.temp = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(patch.dict(ns, {'HISTORY_CSV':str(self.temp/'history.csv'), 'RUN_CSV':str(self.temp/'run.csv'), 'STORAGE_STATE_PATH':str(self.temp/'state.json'), 'INPUT_CSV':str(self.temp/'parts.csv')}))
        Path(ns['INPUT_CSV']).write_text('PartNumber,ProductURL\n', encoding='utf-8')
        self.stack.enter_context(patch.object(ns['asyncio'], 'sleep', new=AsyncMock()))

    def test_clean_price_fragment(self):
        self.assertEqual(ns['build_price_from_fragment_text']('$', ' 1,249.00 '),'$1,249.00')
        self.assertIsNone(ns['build_price_from_fragment_text']('$','Unavailable'))
        self.assertEqual(ns['parse_price']('$1,249.00'),1249)

    def test_body_fallback_can_pick_unrelated_price(self):
        self.assertEqual(ns['extract_price_token']('Delivery $5.00 Product $249.00'),'$5.00')

    def test_sku_shape_is_not_identity_validation(self):
        self.assertTrue(ns['looks_like_sku']('DEMO-WRONG'))
        self.assertFalse(ns['looks_like_sku']('$249.00'))

    def test_history_appends_one_header(self):
        p = str(self.temp/'observations.csv')
        ns['append_row'](p, {'part':'A'}, ['part'])
        ns['append_row'](p, {'part':'B'}, ['part'])
        self.assertEqual(Path(p).read_text().splitlines(), ['part','A','B'])

    def test_snapshot_replaces_old_rows(self):
        p = str(self.temp/'snapshot.csv')
        ns['write_csv_atomic'](p,['part'],[{'part':'OLD'}])
        ns['write_csv_atomic'](p,['part'],[{'part':'NEW'}])
        self.assertEqual(Path(p).read_text().splitlines(), ['part','NEW'])
        self.assertFalse(Path(p+'.tmp').exists())

    def test_replacement_failure_uses_delete_then_rename(self):
        p = str(self.temp/'snapshot.csv')
        Path(p).write_text('old', encoding='utf-8')
        original_remove = ns['os'].remove
        with patch.object(ns['os'],'replace',side_effect=PermissionError('Fictional')), patch.object(ns['os'],'remove',wraps=original_remove) as removed:
            ns['write_csv_atomic'](p,['part'],[{'part':'NEW'}])
        removed.assert_called_once_with(p)

    def test_new_context_loads_existing_storage(self):
        Path(ns['STORAGE_STATE_PATH']).write_text('{}', encoding='utf-8')
        obj = ns['AutozoneMXScraperAsync']()
        page = SimpleNamespace(evaluate=AsyncMock())
        context = SimpleNamespace(new_page=AsyncMock(return_value=page))
        obj._browser = SimpleNamespace(new_context=AsyncMock(return_value=context))
        self.loop.run_until_complete(obj._create_new_context())
        self.assertEqual(obj._browser.new_context.call_args.kwargs['storage_state'], ns['STORAGE_STATE_PATH'])

    def test_recycling_at_configured_cadence(self):
        obj = ns['AutozoneMXScraperAsync'](products_per_ctx=2)
        obj._create_new_context = AsyncMock()
        obj._page = SimpleNamespace(goto=AsyncMock())
        self.loop.run_until_complete(obj._recycle_context_if_needed())
        obj._create_new_context.assert_not_awaited()
        self.loop.run_until_complete(obj._recycle_context_if_needed())
        obj._create_new_context.assert_awaited_once()

    def fake_scraper(self, fail=False):
        record = {'itemtitle':'Example component','sku':'DEMO-SKU','part_no':'DEMO-MFG','price_raw':None,'price_numeric':None,'product_url':'https://example.invalid/p/demo'}
        return SimpleNamespace(start=AsyncMock(),stop=AsyncMock(),store_name='Example store',go_to_product_page=AsyncMock(side_effect=RuntimeError('Fictional failure') if fail else None),extract_product_data=AsyncMock(return_value=record),_context=SimpleNamespace(storage_state=AsyncMock()))

    def run_fake_rows(self, rows, fake):
        with patch.dict(ns, {'pd':SimpleNamespace(read_csv=lambda *a,**kw:FakeTable(rows)), 'AutozoneMXScraperAsync':lambda **kw:fake}):
            self.loop.run_until_complete(ns['main']())

    def test_runner_saves_missing_price_and_refreshes_state(self):
        fake = self.fake_scraper()
        self.run_fake_rows([{'PartNumber':'DEMO-100','ProductURL':''}],fake)
        self.assertEqual(Path(ns['RUN_CSV']).read_bytes(),Path(ns['HISTORY_CSV']).read_bytes())
        fake._context.storage_state.assert_awaited_once()
        fake.stop.assert_awaited_once()

    def test_runner_persists_handled_navigation_failure(self):
        fake = self.fake_scraper(fail=True)
        self.run_fake_rows([{'PartNumber':'DEMO-100','ProductURL':''}],fake)
        with open(ns['RUN_CSV'],newline='',encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]['price_raw'],'ERROR: RuntimeError')
        fake._context.storage_state.assert_not_awaited()

    def test_blank_row_skips_and_duplicate_inputs_remain(self):
        fake = self.fake_scraper()
        self.run_fake_rows([{'PartNumber':'','ProductURL':''},{'PartNumber':'DEMO','ProductURL':''},{'PartNumber':'DEMO','ProductURL':''}], fake)
        self.assertEqual(fake.go_to_product_page.await_count,2)
        with open(ns['RUN_CSV'],newline='',encoding='utf-8') as f:
            self.assertEqual(len(list(csv.DictReader(f))),2)

    def test_state_save_failure_does_not_prevent_csv_write(self):
        fake = self.fake_scraper()
        fake._context.storage_state.side_effect = OSError('Fictional failure')
        self.run_fake_rows([{'PartNumber':'DEMO','ProductURL':''}], fake)
        self.assertTrue(Path(ns['RUN_CSV']).exists())

if __name__ == '__main__':
    unittest.main()
