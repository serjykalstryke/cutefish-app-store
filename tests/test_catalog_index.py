"""Local previews must never become authoritative source or package data."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    'backend', Path(__file__).parents[1] / 'backend/app_store_backend.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class IndexTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.enterContext(patch.dict(os.environ, {
            'XDG_CACHE_HOME': str(root / 'cache'), 'XDG_CONFIG_HOME': str(root),
            'FLATPAK_USER_DIR': str(root / 'user'), 'FLATPAK_SYSTEM_DIR': str(root / 'system'),
        }))
        self.events = []
        self.enterContext(patch.object(b, 'emit', side_effect=self.events.append))
        self.enterContext(patch.object(b.shutil, 'which', return_value='/usr/bin/flatpak'))
        self.enterContext(patch.object(b, 'flatpak_remote_catalog_releases', return_value={}))
        self.release = self.enterContext(patch.object(b, 'catalog_releases', return_value={}))
        self.deb = dict(name='Éditeur', keywords=['drawing'], summary='Paint',
                        categories=['RasterGraphics'], desktop_app=True)
        self.enterContext(patch.object(b, 'appstream', return_value={
            'editor': self.deb, 'unavailable': dict(self.deb, name='Missing')}))
        self.meta = {
            ('org.mozilla.firefox', 'x86_64', branch, remote):
                dict(name='Firefox', categories=['WebBrowser'], summary='Fast', desktop_app=True)
            for branch, remote in [('stable', 'remote'), ('beta', 'remote'), ('stable', 'removed')]
        }
        self.enterContext(patch.object(b, 'flatpak_appstream', return_value=self.meta))
        self.run = self.enterContext(patch.object(b, 'run', side_effect=self.command))

    def command(self, args, **kwargs):
        if '--default-arch' in args:
            return 'x86_64'
        if 'remote-ls' in args:
            return ('org.mozilla.firefox\tx86_64\tstable\tremote\n'
                    'org.mozilla.firefox\tx86_64\tbeta\tremote\n') if '--user' in args else ''
        if 'pkgnames' in args:
            return 'editor\n'
        if args[:2] == ['apt-cache', 'search']:
            return ''
        self.fail(args)

    def build(self):
        result = b.discover_apps(progressive=True)
        self.assertTrue(b.index_path().is_file())
        self.events.clear()
        return result

    def test_warm_featured_precedes_live_refresh(self):
        initial = self.build()
        with patch.object(b, 'write_catalog_index', side_effect=AssertionError('warm rebuild')):
            def refresh(*args, **kwargs):
                self.assertEqual(self.events[0]['items'], b.featured_preview(initial['items']))
                return self.command(*args, **kwargs)
            self.run.side_effect = refresh
            result = b.discover_apps(progressive=True)
        self.assertEqual(initial, result)

    def test_changed_live_card_updates_next_launch(self):
        self.build()
        self.meta[('org.mozilla.firefox', 'x86_64', 'stable', 'remote')]['summary'] = 'New'
        b.discover_apps(progressive=True)
        self.assertEqual(self.events[0]['items'][0]['summary'], 'Fast')
        self.assertEqual(b.read_catalog_index(b.catalog_stamp())[0]['summary'], 'New')

    def test_broad_preview_preserves_late_exact_match(self):
        entries = [dict(id=f'app{i}', source='flatpak', name=f'App {i}') for i in range(750)]
        entries.append(dict(id='org.example.App', source='flatpak', name='App'))
        b.write_catalog_index(b.catalog_stamp(), [], entries, {})
        self.assertEqual(b.local_matches('app', ['flatpak'])[0]['name'], 'App')

    def test_new_query_uses_categories_keywords_unicode_and_exact_sources(self):
        self.build()
        with patch.object(b, 'run', side_effect=AssertionError('external command')):
            for query in ('drawing', 'image editors', 'ÉD', 'dite'):
                self.assertEqual([i['id'] for i in b.local_matches(query, ['deb'])], ['editor'])
            self.assertFalse(b.local_matches('Missing', ['deb']))
            self.assertFalse(b.local_matches('Firefox', ['deb', 'snap', 'appimage']))
            matches = b.local_matches('web browsers', ['flatpak'])
            self.assertEqual([(m['scope'], m['arch'], m['remote'], m['branch']) for m in matches],
                             [('user', 'x86_64', 'remote', 'stable')])

    def test_live_results_replace_preview_without_leaking_targets(self):
        self.build()
        request = dict(mode='search', query='firefox', source='flatpak', progressive=True)
        ready = threading.Event()
        started = threading.Event()
        def provider(source, query):
            started.set()
            self.assertTrue(ready.wait(timeout=3))
            self.assertEqual(self.events[0]['completed'], 0)
            preview = self.events[0]['result']
            self.assertEqual(preview['items'], [])
            self.assertEqual(preview['previews'][0]['name'], 'Firefox')
            self.assertFalse({'id', 'source', 'installed', 'path'} & preview['previews'][0].keys())
            return dict(items=[], warnings=['removed'])
        def preview(event):
            self.assertTrue(started.wait(timeout=3))
            self.events.append(event)
            ready.set()
        with patch.object(b, 'search_provider', side_effect=provider), patch.object(b, 'emit', side_effect=preview):
            self.assertEqual(b.listing(request), dict(items=[], warnings=['removed'], total=0, message=''))

    def test_pending_cards_disappear_when_source_finishes_or_live_group_exists(self):
        self.build()
        matches = b.local_matches('firefox', ['flatpak'])
        self.assertFalse(b.pending_previews(matches, {'deb'}, []))
        live, _ = b.group_search_results(matches)
        self.assertFalse(b.pending_previews(matches, {'flatpak'}, live))

    def write_feed(self, entries):
        path = b.cache_home() / 'appimage-feed.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        b.atomic_file(path, json.dumps({'items': entries}).encode())
        return path

    def test_appimage_index_matches_full_scan_and_keeps_detail_metadata(self):
        entries = [
            dict(name='Éditeur', categories=['RasterGraphics'], description='<p>Paint &amp; draw</p>',
                 icons=['Editor/icon.png'], screenshots=['Editor/screen.png']),
            dict(name='Other', description='Photo editing'),
            dict(name='Viewer', categories=['RasterGraphics', 'Viewer']),
            None, dict(name=None),
        ]
        self.write_feed(entries)
        queries = ['image editors', 'ÉD', 'paint draw', 'viewer', 'not found', '%_']
        with patch.object(b, 'write_appimage_index', side_effect=OSError('read-only cache')):
            expected = [b.appimage_catalog(q) for q in queries]
        self.assertEqual(b.appimage_catalog(queries[0]), expected[0])
        with patch.object(Path, 'read_text', side_effect=AssertionError('full feed read')), \
             patch.object(b.urllib.request, 'urlopen', side_effect=AssertionError('network')):
            self.assertEqual([b.appimage_catalog(q) for q in queries], expected)
            previews = b.local_matches('photo editors', ['appimage'])
        self.assertEqual({i['name'] for i in previews}, {'Éditeur', 'Other'})
        self.assertEqual(b.appimage_feed(), entries)
        self.assertFalse(b.local_matches('photo editors', ['snap']))

    def test_appimage_download_index_replacement_and_expiry(self):
        with patch.object(b.urllib.request, 'urlopen') as fetch:
            fetch.return_value.__enter__.return_value.read.return_value = b'{"items":[{"name":"Editor"}]}'
            original = b.appimage_catalog('editor')
            self.assertTrue(original)
            self.assertTrue(b.local_matches('editor', ['appimage']))
            self.assertEqual(fetch.call_count, 1)
        index = b.cache_home() / 'appimage.sqlite'
        index.write_bytes(b'incomplete')
        self.assertFalse(b.local_matches('editor', ['appimage']))
        self.assertEqual(b.appimage_catalog('editor'), original)
        self.assertTrue(b.local_matches('editor', ['appimage']))
        path = self.write_feed([dict(name='New App')])
        self.assertFalse(b.local_matches('editor', ['appimage']))
        self.assertFalse(b.appimage_catalog('editor'))
        self.assertTrue(b.local_matches('new', ['appimage']))
        past = time.time() - b.INDEX_MAX_AGE - 1
        os.utime(path, (past, past))
        self.assertFalse(b.local_matches('new', ['appimage']))
        with patch.object(b.urllib.request, 'urlopen', side_effect=OSError('offline')):
            with self.assertRaises(b.AppStoreError):
                b.appimage_catalog('new')

    def test_appimage_shortlist_does_not_limit_provider_or_drop_late_exact_matches(self):
        self.write_feed([dict(name=f'App {n}') for n in range(700)] + [dict(name='App')])
        items = b.appimage_catalog('app')
        self.assertEqual(len(items), b.LIMIT)
        self.assertEqual(items[0]['name'], 'App')
        self.assertEqual(b.local_matches('app', ['appimage'])[0]['name'], 'App')
        self.assertEqual(b.appimage_catalog('app')[0], items[0])

    def test_snap_preview_reused_across_queries_and_replaced_by_live_data(self):
        item = dict(source='snap', scope='system', id='example', name='Example', common_ids=['org.demo.App'],
                    summary='Private web browser', installed=True, revision='10', channel='stable',
                    tracking_channel='latest/stable', description='Tabbed windows', path='/private')
        with patch.object(b, 'inventory_provider', return_value=[item]):
            b.search_provider('snap', 'example')
        self.assertTrue(b.local_matches('tabbed', ['snap']))
        self.assertFalse(b.local_matches('example', ['appimage']))
        ready = threading.Event()

        def live(source, mode, query):
            self.assertTrue(ready.wait(timeout=3))
            return [dict(item, installed=False, revision='11', summary='Updated web browser')]

        def show(event):
            self.events.append(event)
            ready.set()

        request = dict(mode='search', source='snap', query='web browsers', progressive=True)
        with patch.object(b, 'inventory_provider', side_effect=live), patch.object(b, 'emit', side_effect=show):
            result = b.listing(request)
        self.assertEqual(self.events[0]['completed'], 0)
        preview = self.events[0]['result']['previews'][0]
        self.assertEqual(set(preview), {'application_key', 'name', 'summary', 'icon', 'application_sources'})
        self.assertEqual(preview['summary'], item['summary'])
        self.assertEqual(preview['application_key'], result['items'][0]['application_key'])
        self.assertFalse(result['items'][0]['installed'])
        self.assertEqual(result['items'][0]['revision'], '11')
        self.assertEqual(b.local_matches('example', ['snap'])[0]['summary'], 'Updated web browser')
        self.assertNotIn(b'/private', b.snap_index_path('stable').read_bytes())

    def test_failed_snap_refresh_never_returns_cached_install_actions(self):
        item = dict(id='example', name='Example', channel='latest/stable', installed=True)
        b.remember_snaps([item], 'stable')
        ready = threading.Event()

        def offline(*args):
            self.assertTrue(ready.wait(timeout=3))
            raise b.AppStoreError('offline')

        with patch.object(b, 'inventory_provider', side_effect=offline), \
             patch.object(b, 'emit', side_effect=lambda event: ready.set()):
            result = b.listing(dict(mode='search', source='snap', query='example', progressive=True))
        self.assertEqual(result['warnings'], ['snap: offline'])
        self.assertFalse(result['items'])
        self.assertNotIn('previews', result)

    def test_snap_cache_bounds_release_and_fallback(self):
        entries = [dict(id=f'demo-{i}', name=f'Demo {i}', channel='latest/stable') for i in range(4)]
        with patch.object(b, 'SNAP_PREVIEW_LIMIT', 2):
            b.remember_snaps(entries, 'stable')
        self.assertEqual([i['id'] for i in b.local_matches('demo', ['snap'])], ['demo-2', 'demo-3'])
        self.release.return_value = {'snap': 'beta'}
        self.assertFalse(b.local_matches('demo', ['snap']))
        b.remember_snaps([dict(entries[0], channel='latest/beta')], 'beta')
        self.assertEqual(b.local_matches('demo', ['snap'])[0]['channel'], 'latest/beta')
        with patch.object(b.time, 'time', return_value=time.time() + b.INDEX_MAX_AGE + 1):
            self.assertFalse(b.local_matches('demo', ['snap']))
        self.release.return_value = {}
        b.snap_index_path('stable').write_bytes(b'incomplete')
        self.assertFalse(b.local_matches('demo', ['snap']))
        with patch.object(b, 'inventory_provider', return_value=entries):
            self.assertEqual(len(b.search_provider('snap', 'demo')['items']), 4)
        self.assertEqual(len(b.local_matches('demo', ['snap'])), 4)

    def test_all_sources_share_one_preview_and_cache_failures_are_independent(self):
        self.build()
        self.write_feed([dict(name='Firefox')])
        b.appimage_catalog('firefox')
        b.remember_snaps([dict(id='firefox', name='Firefox', channel='latest/stable',
                               common_ids=['org.mozilla.firefox'])], 'stable')
        sources = {'deb', 'flatpak', 'snap', 'appimage'}
        matches = b.local_matches('firefox', sources)
        cards = b.pending_previews(matches, sources, [])
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]['application_sources'], 'Flatpak · Snap · AppImage')
        live, _ = b.group_search_results([i for i in matches if i['source'] == 'appimage'])
        self.assertFalse(b.pending_previews(matches, sources - {'appimage'}, live))
        self.assertEqual(live[0]['application_sources'], 'AppImage')
        b.index_path().write_bytes(b'broken')
        self.assertEqual({m['source'] for m in b.local_matches('firefox', sources)}, {'snap', 'appimage'})

    def test_legacy_requests_do_not_touch_index(self):
        with patch.object(b, 'catalog_stamp', side_effect=AssertionError('cache access')), \
             patch.object(b, 'inventory_provider', return_value=[]):
            b.discover_apps()
            b.listing(dict(mode='search', source='deb', query='paint'))
            b.listing(dict(mode='installed', progressive=True))
        self.assertEqual(self.events, [])

    def test_catalog_changes_and_release_preferences_invalidate(self):
        self.build()
        self.release.return_value = {'flatpak': 'beta'}
        self.assertFalse(b.local_matches('firefox', ['flatpak']))
        self.build()
        self.assertEqual(b.local_matches('firefox', ['flatpak'])[0]['branch'], 'beta')
        path = b.flatpak_root('user') / 'repo/config'
        path.parent.mkdir(parents=True)
        path.write_text('changed')
        self.assertFalse(b.local_matches('firefox', ['flatpak']))

    def test_invalid_expired_or_missing_database_falls_back_and_rebuilds(self):
        self.assertFalse(b.local_matches('editor', ['deb']))
        self.build()
        path = b.index_path()
        past = time.time() - b.INDEX_MAX_AGE - 1
        os.utime(path, (past, past))
        self.assertFalse(b.local_matches('editor', ['deb']))
        path.write_bytes(b'broken')
        self.assertFalse(b.local_matches('editor', ['deb']))
        self.build()
        self.assertTrue(b.local_matches('editor', ['deb']))

    def test_failed_write_or_changed_catalog_never_replaces_reader_snapshot(self):
        self.build()
        path = b.index_path()
        old = path.stat().st_ino
        b.write_catalog_index('outdated', [], [], {})
        self.assertEqual(old, path.stat().st_ino)
        with patch.object(b, 'read_catalog_index', return_value=None), \
             patch.object(b, 'write_catalog_index', side_effect=OSError):
            self.assertEqual(b.discover_apps(progressive=True)['items'][0]['name'], 'Firefox')
        self.assertEqual(old, path.stat().st_ino)

    def test_failure_of_one_source_does_not_publish_partial_index(self):
        with patch.object(b, 'discover_debian_candidates', return_value=([], ['offline'])):
            result = b.discover_apps(progressive=True)
        self.assertEqual(result['warnings'], ['offline'])
        self.assertTrue(result['items'])
        self.assertFalse(b.index_path().exists())


if __name__ == '__main__':
    unittest.main()
