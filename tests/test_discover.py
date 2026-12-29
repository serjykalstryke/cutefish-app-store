"""Discovery availability and preservation of imports across the app rename."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import threading
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('backend',Path(__file__).parents[1]/'backend/app_store_backend.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

class DiscoverTests(unittest.TestCase):
    def setUp(self):
        self.catalog=patch.object(b,'catalog_releases',return_value={});self.catalog.start()
        self.remotes=patch.object(b,'flatpak_remote_catalog_releases',return_value={});self.remotes.start()
    def tearDown(self):self.catalog.stop();self.remotes.stop()

    def test_featured_apps_require_configured_available_refs(self):
        meta={('org.mozilla.firefox','x86_64','stable','flathub'):dict(name='Firefox',desktop_app=True,summary='Browser'),
              ('org.gimp.GIMP','x86_64','stable','removed'):dict(name='GIMP',desktop_app=True),
              ('org.kde.krita','aarch64','stable','flathub'):dict(name='Krita',desktop_app=True)}
        def run(args,**kw):
            if '--default-arch' in args:return 'x86_64\n'
            if 'remote-ls' in args:return 'org.mozilla.firefox\tx86_64\tstable\tflathub\n'
            if 'apt-cache' in args:return ''
            self.fail(args)
        with patch.object(b.shutil,'which',return_value='/usr/bin/flatpak'),patch.object(b,'flatpak_appstream',return_value=meta),patch.object(b,'appstream',return_value={}),patch.object(b,'run',side_effect=run):
            result=b.discover_apps()
        self.assertEqual([i['id'] for i in result['items']],['org.mozilla.firefox'])
        self.assertEqual(result['items'][0]['query'],'firefox')
    def test_debian_catalog_is_a_working_fallback_without_flatpak(self):
        with patch.object(b.shutil,'which',return_value=None),patch.object(b,'run',return_value='vlc - Multimedia player\n'),patch.object(b,'appstream',return_value={}):
            result=b.discover_apps()
        self.assertEqual([(i['feature_name'],i['source']) for i in result['items']],[('VLC','deb')])
    def test_missing_apps_are_never_fabricated(self):
        with patch.object(b.shutil,'which',return_value=None),patch.object(b,'run',return_value=''),patch.object(b,'appstream',return_value={}):
            self.assertEqual(b.discover_apps()['items'],[])
    def test_one_source_failure_does_not_hide_available_native_featured_apps(self):
        def run(args,**kw):
            if args[0]=='flatpak':raise b.AppStoreError('offline')
            return 'gimp - Image editor\n'
        with patch.object(b.shutil,'which',return_value='/usr/bin/flatpak'),patch.object(b,'run',side_effect=run),patch.object(b,'appstream',return_value={}):
            result=b.discover_apps()
        self.assertEqual(result['items'][0]['feature_name'],'GIMP');self.assertTrue(result['warnings'])
    def test_all_discover_categories_use_app_metadata(self):
        for query,category in [('internet','Network'),('graphics','Graphics'),('office','Office'),('audio video','AudioVideo'),('development','Development'),('games','Game'),('education','Education'),('utilities','Utility')]:
            with self.subTest(query=query):
                item=dict(id='org.example.App',name='Example',source='flatpak',categories=[category],desktop_app=True)
                self.assertGreater(b.search_score(item,query),0)
                self.assertEqual(b.search_score(dict(item,categories=[],description='Mentions '+query),query),0)


    def test_discover_providers_execute_concurrently(self):
        barrier = threading.Barrier(2)

        def flatpak():
            barrier.wait(timeout=5)
            return [], ["flatpak: fixture warning"]

        def debian():
            barrier.wait(timeout=5)
            return [], ["deb: fixture warning"]

        with (
            patch.object(b, "discover_flatpak_candidates", side_effect=flatpak),
            patch.object(b, "discover_debian_candidates", side_effect=debian),
        ):
            result = b.discover_apps()

        self.assertEqual(result["items"], [])
        self.assertEqual(
            result["warnings"],
            ["flatpak: fixture warning", "deb: fixture warning"],
        )


class RenameMigrationTests(unittest.TestCase):
    package = 'cutefish-store'
    app_id = 'org.cutefish.Store'

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.env=patch.dict(os.environ,{'XDG_DATA_HOME':str(self.root/'data')});self.env.start()
        self.legacy=self.root/'data'/self.package/'appimages'
        self.raw=b'\x7fELF\x02\x01\x01\x00AI\x02'+bytes(64)
        self.ident=b.hashlib.sha256(self.raw).hexdigest()
        self.old=self.legacy/self.ident;self.old.mkdir(parents=True)
        (self.old/'application.AppImage').write_bytes(self.raw)
        (self.old/'icon.png').write_bytes(b'icon fixture')
        self.meta=dict(source='appimage',id=self.ident,name='An Imported App',path=str(self.old/'application.AppImage'),icon=str(self.old/'icon.png'),installed=True,metadata_version=b.APPIMAGE_METADATA_VERSION)
        (self.old/'metadata.json').write_text(json.dumps(self.meta))
        self.download=self.root/'Original Download.AppImage';self.download.write_bytes(self.raw)
        self.apps=self.root/'data/applications';self.apps.mkdir()
        self.old_launcher=self.apps/(self.app_id+'.AppImage-'+self.ident+'.desktop')
        self.old_launcher.write_text(b.appimage_launcher(self.meta))
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_import_paths_artwork_and_menu_entry_migrate_without_touching_download(self):
        b.migrate_legacy_library();items=b.appimage_items();self.assertEqual(len(items),1)
        item=items[0];self.assertIn('cutefish-app-store/appimages',item['path'])
        self.assertEqual(Path(item['path']).read_bytes(),self.raw)
        self.assertTrue(Path(item['icon']).is_file());self.assertFalse(self.old_launcher.exists())
        launcher=self.apps/('org.cutefish.AppStore.AppImage-'+self.ident+'.desktop')
        self.assertIn(item['path'],launcher.read_text());self.assertEqual(self.download.read_bytes(),self.raw)
        b.migrate_legacy_library();self.assertEqual(b.appimage_items(),items)
        with b.mutation_lock():
            self.assertEqual(b.appimage_items(), items)
    def test_interrupted_directory_move_is_resumed_from_the_old_launcher(self):
        dest=b.state_dir()/'appimages'/self.ident;dest.parent.mkdir();self.old.rename(dest)
        b.migrate_legacy_library()
        self.assertEqual(json.loads((dest/'metadata.json').read_text())['path'],str(dest/'application.AppImage'))
        self.assertFalse(self.old_launcher.exists())
    def test_invalid_old_image_is_preserved_and_not_executed_or_overwritten(self):
        (self.old/'application.AppImage').write_bytes(b'changed')
        with self.assertRaises(b.AppStoreError):b.migrate_legacy_library()
        self.assertTrue(self.old_launcher.exists());self.assertTrue(self.old.exists())
    def test_active_old_transaction_prevents_migration(self):
        import fcntl
        with open(self.legacy.parent/'transaction.lock','a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaisesRegex(b.AppStoreError,'Finish the operation'):b.migrate_legacy_library()
        self.assertTrue(self.old.exists())
    def test_existing_new_import_retains_its_own_metadata(self):
        import shutil
        dest=b.state_dir()/'appimages'/self.ident;dest.parent.mkdir();shutil.copytree(self.old,dest)
        meta=dict(self.meta,name='Newer Name',path=str(dest/'application.AppImage'),icon=str(dest/'icon.png'))
        (dest/'metadata.json').write_text(json.dumps(meta));b.migrate_legacy_library()
        self.assertEqual(json.loads((dest/'metadata.json').read_text())['name'],'Newer Name')
        self.assertTrue((self.legacy/('.migrated-'+self.ident)).exists())
    def test_symlinked_legacy_library_is_not_followed(self):
        import shutil
        shutil.rmtree(self.legacy);self.legacy.symlink_to(self.root)
        with self.assertRaisesRegex(b.AppStoreError,'symbolic link'):b.migrate_legacy_library()

class AppCenterUpgradeTests(RenameMigrationTests):
    package = 'cutefish-app-center'
    app_id = 'org.cutefish.AppCenter'

    def test_existing_state_is_used_until_a_new_record_exists(self):
        with patch.dict(os.environ, XDG_CONFIG_HOME=str(self.root/'data'),
                        CUTEFISH_APP_STORE_PREFERENCES=''):
            record = self.legacy.parent / 'preferences.json'
            record.write_text(json.dumps(dict(version=1, update_check_interval='daily')))
            self.assertEqual(b.read_preferences()['update_check_interval'], 'daily')
            new = b.state_dir() / 'preferences.json'
            new.write_text(json.dumps(dict(version=1, update_check_interval='weekly')))
            self.assertEqual(b.read_preferences()['update_check_interval'], 'weekly')
            self.assertEqual(json.loads(record.read_text())['update_check_interval'], 'daily')

        report = self.legacy.parent / 'update-check.json'
        report.write_text(json.dumps(dict(version=1, update_count=3, complete=True,
                                          checked_at=42, warnings=[])))
        self.assertEqual(b.dispatch({'op': 'update_check_status'})['update_count'], 3)
        history = self.legacy.parent / 'update-history.json'
        history.write_text(json.dumps(dict(version=1, entries=[])))
        history.chmod(0o600)
        with b.mutation_lock() as records:
            journal = b.UpdateJournal(records, 'Upgrade', [])
            journal.record('completed', 'Saved', [], [], [], [])
        self.assertEqual(b.update_history()['entries'][0]['title'], 'Upgrade')
        self.assertEqual(json.loads(history.read_text())['entries'][0]['title'], 'Upgrade')


if __name__=='__main__':unittest.main()
