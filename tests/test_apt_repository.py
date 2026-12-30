"""Verify both architectures and fail closed on modified release data."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

script = Path(__file__).parents[1] / 'scripts/apt_repository.py'
spec = importlib.util.spec_from_file_location('archive', script)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.packages = self.root / 'packages'
        self.packages.mkdir()
        for arch in ('amd64', 'arm64'):
            tree = self.root / arch
            (tree / 'DEBIAN').mkdir(parents=True)
            (tree / 'DEBIAN/control').write_text(
                f'Package: cutefish-app-store\nVersion: 1.0.0\nArchitecture: {arch}\n'
                'Maintainer: Test <test@example.org>\nDescription: test package\n')
            subprocess.run(['dpkg-deb', '--build', tree, self.packages], check=True, stdout=subprocess.DEVNULL)
        self.debs = sorted(self.packages.glob('*.deb'))
        self.write_checksums()

    def write_checksums(self):
        (self.packages / 'SHA256SUMS').write_text(''.join(
            f'{archive.digest(path)}  {path.name}\n' for path in self.debs))

    def build(self):
        return archive.generate('1.0.0', self.packages, self.root / 'site', 'Wed, 01 Jan 2025 00:00:00 GMT')

    def test_signed_payload_binds_both_indexes_to_package_bytes(self):
        release = self.build()
        for arch, deb in zip(('amd64', 'arm64'), self.debs):
            path = release.parent / 'main' / ('binary-' + arch) / 'Packages'
            self.assertIn(archive.digest(path), release.read_text())
            self.assertIn(f'Filename: pool/{deb.name}\n', path.read_text())
            self.assertIn(f'SHA256: {archive.digest(deb)}\n', path.read_text())

    def test_rejects_wrong_architecture_even_if_checksums_match(self):
        self.debs[0].write_bytes(self.debs[1].read_bytes())
        self.write_checksums()
        with self.assertRaisesRegex(ValueError, 'Architecture'):
            self.build()

    def test_changed_checksums_cannot_be_signed(self):
        (self.packages / 'SHA256SUMS').write_text('incomplete')
        with self.assertRaisesRegex(ValueError, 'checksums'):
            self.build()


if __name__ == '__main__':
    unittest.main()
