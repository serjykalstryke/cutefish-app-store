"""Flatpak removal must stay within the reviewed installation and choices."""
import importlib.util
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

spec = importlib.util.spec_from_file_location('backend', Path(__file__).parents[1] / 'backend/app_store_backend.py')
store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store)

APP = 'org.example.Editor'
REF = f'app/{APP}/x86_64/stable'
LOCALE = f'runtime/{APP}.Locale/x86_64/stable'
RUNTIME = 'runtime/org.example.Platform/x86_64/1'
OLDER = 'runtime/org.example.Old/x86_64/1'
PREFIX = ['flatpak', '--user', 'uninstall', '--assumeyes', '--noninteractive']


def installed(ref):
    item = Mock()
    item.format_ref.return_value = ref
    item.get_name.return_value = ref.split('/')[1]
    item.get_commit.return_value = '1' * 64
    item.get_origin.return_value = 'local'
    item.get_installed_size.return_value = 1024
    return item


class FlatpakRemovalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.enterContext(patch.dict(os.environ, HOME=directory.name, XDG_DATA_HOME=directory.name,
                                     XDG_CACHE_HOME=directory.name, XDG_STATE_HOME=directory.name))
        self.target = dict(source='flatpak', scope='user', id=APP, branch='stable', arch='x86_64', remote='local')
        self.app, self.locale, self.runtime, self.old = map(installed, (REF, LOCALE, RUNTIME, OLDER))
        self.user, self.system = Mock(), Mock()
        self.user.list_installed_refs.return_value = [self.app, self.locale, self.runtime, self.old]
        self.user.list_installed_refs_by_kind.return_value = [self.app]
        self.system.list_installed_refs_by_kind.return_value = []
        self.system_path = self.home / 'system'
        (self.system_path / 'app').mkdir(parents=True)
        self.system.get_path.return_value.get_path.return_value = str(self.system_path)
        self.running = ''
        self.user.list_unused_refs.return_value = [self.old]
        self.user.list_unused_refs_with_options.return_value = [self.runtime, self.old, self.locale]

        flatpak = Mock()
        flatpak.Installation.new_user.return_value = self.user
        flatpak.get_system_installations.return_value = [self.system]
        glib = SimpleNamespace(Error=RuntimeError, Variant=lambda signature, value: value)
        self.transaction = flatpak.Transaction.new_for_installation.return_value
        signals = {}
        self.transaction.connect.side_effect = lambda name, callback: signals.update({name: callback})
        self.transaction.run.side_effect = lambda _cancel: self.assertFalse(signals['ready-pre-auth'](self.transaction))
        self.operations = [Mock(), Mock()]
        for op, ref in zip(self.operations, (REF, LOCALE)):
            op.get_ref.return_value = ref
            op.get_operation_type.return_value = flatpak.TransactionOperationType.UNINSTALL
        self.transaction.get_operations.return_value = self.operations
        self.enterContext(patch.object(store, 'flatpak_api', return_value=(flatpak, glib, self.user)))
        self.run = self.enterContext(patch.object(store, 'run', side_effect=self.flatpak_command))
        self.stream = self.enterContext(patch.object(store, 'stream_command'))

    def flatpak_command(self, args):
        if args[1] == '--installations':
            return str(self.system_path) + '\n'
        if args[1] == 'ps':
            return self.running
        return ''

    def test_empty_system_installation_has_no_app_copies(self):
        self.system_path = self.home / 'empty'
        self.assertFalse(self.review()['flatpak_removal']['data_blocked'])

    def test_skipped_system_installation_blocks_data_deletion(self):
        self.system.get_path.return_value.get_path.return_value = str(self.home)
        self.assertTrue(self.review()['flatpak_removal']['data_blocked'])

    def review(self):
        return store.plan(self.target, 'remove')

    def apply(self, plan, delete=False, unused=True):
        return store.dispatch(dict(op='apply', plan=plan, flatpak_options=dict(delete_data=delete, remove_unused=unused)))

    def test_review_only_offers_newly_unused_dependencies(self):
        plan = self.review()
        self.transaction.add_uninstall.assert_called_once_with(REF)
        self.assertEqual([item['id'] for item in plan['changes']], [REF, LOCALE])
        self.user.list_unused_refs_with_options.assert_called_once_with(
            None, None, {'exclude-refs': [REF, LOCALE]}, None)
        self.assertEqual(plan['flatpak_removal']['unused'], [store.removal_record(self.runtime)])
        self.stream.assert_not_called()

    def test_absent_options_preserve_data_and_optional_dependencies(self):
        store.apply(self.review())
        self.stream.assert_called_once_with(PREFIX + ['--', REF])
        self.assertTrue(all(entry.args[0][1] in ('--installations', 'ps') for entry in self.run.call_args_list))

    def test_separate_exact_commands_for_data_and_dependencies(self):
        plan = self.review()
        self.user.list_unused_refs.side_effect = [[self.old], [self.runtime, self.old]]
        result = self.apply(plan, delete=True)
        self.assertFalse(result['cleanup_warning'])
        self.assertEqual(self.stream.call_args_list, [call(PREFIX + ['--delete-data', '--', REF]),
                                                      call(PREFIX + ['--no-related', '--', RUNTIME])])
        self.run.assert_called_with(['flatpak', 'override', '--user', '--reset', '--', APP])

    def test_reject_invalid_options(self):
        plan = self.review()
        for options in ({}, dict(delete_data='false', remove_unused=False), dict(delete_data=True, refs=[OLDER])):
            with self.assertRaises(store.AppStoreError):
                store.apply(plan, options)
        self.stream.assert_not_called()

    def test_shared_data_cannot_be_deleted(self):
        self.system.list_installed_refs_by_kind.return_value = [installed(REF.replace('stable', 'beta'))]
        plan = self.review()
        self.assertTrue(plan['flatpak_removal']['data_blocked'])
        with self.assertRaises(store.AppStoreError):
            self.apply(plan, delete=True)
        self.stream.assert_not_called()
        self.apply(plan, unused=False)
        self.stream.assert_called_once_with(PREFIX + ['--', REF])

    def test_newly_running_application_requires_new_review(self):
        plan = self.review()
        self.running = APP + '\n'
        with self.assertRaisesRegex(store.AppStoreError, 'plan changed'):
            self.apply(plan, delete=True)
        self.stream.assert_not_called()

    def test_unknown_installation_state_or_link_blocks_deletion(self):
        self.system.list_installed_refs_by_kind.side_effect = RuntimeError('unavailable')
        self.assertTrue(self.review()['flatpak_removal']['data_blocked'])
        self.system.list_installed_refs_by_kind.side_effect = None
        (self.home / '.var').symlink_to(self.home)
        self.assertTrue(self.review()['flatpak_removal']['data_blocked'])

    def test_changed_commits_and_dependencies_require_new_review(self):
        plan = self.review()
        for item in (self.app, self.locale, self.runtime):
            item.get_commit.return_value = '2' * 64
            with self.assertRaisesRegex(store.AppStoreError, 'plan changed'):
                self.apply(plan)
            item.get_commit.return_value = '1' * 64
        self.user.list_unused_refs_with_options.return_value = [self.old]
        with self.assertRaisesRegex(store.AppStoreError, 'plan changed'):
            self.apply(plan)
        self.stream.assert_not_called()

    def test_runtime_in_use_after_uninstall_is_retained(self):
        result = self.apply(self.review())
        self.assertTrue(result['cleanup_warning'])
        self.stream.assert_called_once_with(PREFIX + ['--', REF])

    def test_authorization_failure_preserves_settings_and_dependencies(self):
        self.stream.side_effect = store.AppStoreError('Authorization denied')
        with patch.object(store, 'flatpak_installed', return_value={'arch': 'x86_64'}):
            with self.assertRaisesRegex(store.AppStoreError, 'denied'):
                self.apply(self.review(), delete=True)
        self.stream.assert_called_once()
        self.assertTrue(all(entry.args[0][1] in ('--installations', 'ps') for entry in self.run.call_args_list))

    def test_unexpected_app_or_operation_stops_review(self):
        self.operations[1].get_ref.return_value = 'app/org.example.Other/x86_64/stable'
        with self.assertRaises(store.AppStoreError):
            self.review()
        self.operations[1].get_ref.return_value = LOCALE
        self.operations[1].get_operation_type.return_value = 'install'
        with self.assertRaises(store.AppStoreError):
            self.review()
        self.stream.assert_not_called()


if __name__ == '__main__':
    unittest.main()
