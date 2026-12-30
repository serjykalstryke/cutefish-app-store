"""The source helper must never accept arbitrary paths, keys or commands."""
import contextlib
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('backend', ROOT / 'backend/app_store_backend.py')
backend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)


class StoreUpdatesTests(unittest.TestCase):
    def setUp(self):
        self.helper = backend.provider_module('store_updates')
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.helper.ADMIN_UID = os.getuid()
        for name in ('SOURCE', 'PREFERENCES', 'KEYRING'):
            path = root / getattr(self.helper, name).relative_to('/')
            path.parent.mkdir(parents=True)
            path.parent.chmod(0o755)
            setattr(self.helper, name, path)
        self.helper.SOURCE.parent.parent.chmod(0o755)
        self.helper.KEYRING.write_bytes(b'fixture')

    def test_explicit_opt_in_and_removal_are_idempotent(self):
        h = self.helper
        self.assertFalse(h.status()['enabled'])
        h.configure(True)
        h.configure(True)
        self.assertTrue(h.status()['enabled'])
        self.assertIn('Signed-By: /usr/share/keyrings/cutefish-app-store-archive-keyring.asc', h.SOURCE.read_text())
        self.assertIn('URIs: https://serjykalstryke.github.io/cutefish-app-store/apt', h.SOURCE.read_text())
        self.assertIn('Package: cutefish-app-store\n', h.PREFERENCES.read_text())
        self.assertIn('Pin-Priority: -1', h.PREFERENCES.read_text())
        h.configure(False)
        h.configure(False)
        self.assertFalse(h.SOURCE.exists())
        self.assertFalse(h.PREFERENCES.exists())
        self.assertTrue(h.KEYRING.exists())

    def test_modified_files_are_never_overwritten_or_unlinked(self):
        h = self.helper
        h.configure(True)
        h.PREFERENCES.write_text('administrator configuration')
        for enable in (False, True):
            with self.assertRaises(ValueError):
                h.configure(enable)
        self.assertIn('error', h.status())
        self.assertEqual(h.SOURCE.read_bytes(), h.SOURCE_DATA)
        self.assertEqual(h.PREFERENCES.read_text(), 'administrator configuration')

    def test_rejects_symlinks_and_untrusted_directories(self):
        h = self.helper
        h.SOURCE.symlink_to(h.KEYRING)
        with self.assertRaises(ValueError):
            h.configure(True)
        self.assertFalse(h.PREFERENCES.exists())
        h.SOURCE.unlink()
        h.PREFERENCES.parent.chmod(0o777)
        with self.assertRaises(ValueError):
            h.configure(True)
        self.assertFalse(h.SOURCE.exists())

    def test_partial_setup_is_recoverable_and_pins_precede_source(self):
        h = self.helper
        create = h.create

        def fail_at_source(path, data):
            if path == h.SOURCE:
                self.assertTrue(h.PREFERENCES.exists())
                raise OSError('disk full')
            create(path, data)

        with patch.object(h, 'create', side_effect=fail_at_source), self.assertRaises(OSError):
            h.configure(True)
        self.assertFalse(h.PREFERENCES.exists())
        h.PREFERENCES.write_bytes(h.PIN_DATA)
        self.assertTrue(h.status()['incomplete'])
        h.configure(False)
        self.assertFalse(h.status()['incomplete'])

    def test_missing_key_does_not_prevent_cleanup(self):
        h = self.helper
        h.configure(True)
        h.KEYRING.unlink()
        self.assertTrue(h.status()['incomplete'])
        h.configure(False)
        self.assertFalse(h.SOURCE.exists())
        self.assertFalse(h.PREFERENCES.exists())

    def test_no_source_is_created_without_a_key(self):
        h = self.helper
        h.KEYRING.unlink()
        with self.assertRaises(FileNotFoundError):
            h.configure(True)
        self.assertFalse(h.PREFERENCES.exists())
        self.assertFalse(h.SOURCE.exists())

    def test_unsupported_arguments_and_generic_repository_toggles_are_refused(self):
        result = subprocess.run([ROOT / 'backend/store_updates.py', 'enable', '/tmp'], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        for value in ('yes', 1, None, ['enable']):
            with self.assertRaises(backend.AppStoreError):
                backend.configure_store_updates(value)
        target = dict(source='deb', id=str(self.helper.SOURCE) + ':1')
        with self.assertRaisesRegex(backend.AppStoreError, 'store update controls'):
            backend.plan_source(target, 'disable')

    def test_denied_authorization_does_not_invalidate_successful_checks(self):
        with patch.object(backend, 'mutation_lock', return_value=contextlib.nullcontext()), \
             patch.object(backend.subprocess, 'run', return_value=subprocess.CompletedProcess([], 126)) as run, \
             patch.object(backend, 'invalidate_update_check') as invalidate:
            with self.assertRaisesRegex(backend.AppStoreError, 'authorized'):
                backend.configure_store_updates(True)
            self.assertEqual(run.call_args.args[0], ['/usr/bin/pkexec',
                             '/usr/libexec/cutefish-app-store/store_updates.py', 'enable'])
            invalidate.assert_not_called()


if __name__ == '__main__':
    unittest.main()
