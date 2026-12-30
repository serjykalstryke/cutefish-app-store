"""Real ELF fixtures catch missing and accidentally static runtime linkage."""
import configparser
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT=Path(__file__).parents[1]/'scripts/package.py'

@unittest.skipUnless(shutil.which('g++') and shutil.which('readelf') and shutil.which('ldd'), 'requires system C++ build tools')
class PackagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        cls.source=cls.root/'main.cpp'
        cls.source.write_text('#include <iostream>\nint main(){std::cout << "fixture" << std::endl;}\n')
        fixture = (
            '#include <iostream>\n'
            'int main(){std::cout << "fixture" '
            '<< "/usr/libexec/cutefish-app-store/app_store_backend.py" '
            '<< "/usr/share/cutefish-app-store/branding.json" '
            '<< std::endl;}\n'
        )
        cls.source.write_text(fixture)
        cls.build(cls.source,'shared')
        wrong_prefix = cls.root/'wrong-prefix.cpp'
        wrong_prefix.write_text(
            fixture.replace('/usr/', '/usr/local/')
        )
        cls.build(wrong_prefix, 'wrong-prefix')
        cls.build(cls.source,'static','-static-libstdc++')
        library=cls.root/'helper.cpp';library.write_text('extern "C" void missing(); extern "C" void helper(){missing();}\n')
        subprocess.run(['g++','-fPIC','-shared',str(library),'-Wl,-soname,libfixture.so','-o',str(cls.root/'libfixture.so')],check=True,capture_output=True)
        caller=cls.root/'caller.cpp';caller.write_text('#include <iostream>\nextern "C" void helper();int main(){std::cout << "fixture";helper();}\n')
        cls.build(caller,'unresolved','-L'+str(cls.root),'-lfixture','-Wl,-rpath,$ORIGIN','-Wl,--allow-shlib-undefined')
        cls.build(caller,'missing-lib','-L'+str(cls.root),'-lfixture','-Wl,-rpath,$ORIGIN/missing','-Wl,--allow-shlib-undefined')
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    @classmethod
    def build(cls,source,name,*flags):
        subprocess.run(['g++',str(source),'-o',str(cls.root/name),*flags],check=True)
    def check(self,name):
        return subprocess.run([sys.executable,str(SCRIPT),str(self.root/name),'--check-only'],capture_output=True,text=True)
    def test_shared_runtime_passes_without_writing_package(self):
        result=self.check('shared');self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Runtime dependencies verified',result.stdout)
        self.assertEqual(list(self.root.glob('*.deb')),[])
    @unittest.skipUnless(shutil.which('dpkg-deb'), 'requires Debian packaging tools')
    def test_installed_app_store_identity_and_upgrade(self):
        package = 'cutefish-app-store'
        app_id = 'org.cutefish.AppStore'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run([sys.executable, str(SCRIPT), str(self.root/'shared')],
                           cwd=root, check=True, capture_output=True)
            deb, = root.glob(package + '_*.deb')
            def field(name):
                return subprocess.check_output(['dpkg-deb', '-f', deb, name], text=True).strip()

            self.assertEqual(field('Package'), package)
            # The last App Center package conflicts with anything providing
            # cutefish-store, even when it replaces App Center itself.
            self.assertEqual(field('Provides').split()[0], 'cutefish-app-center')
            self.assertNotIn('cutefish-store', field('Provides'))
            for relation in ('Replaces', 'Conflicts'):
                names = {item.strip().split()[0] for item in field(relation).split(',')}
                self.assertTrue({'cutefish-app-center', 'cutefish-store'} <= names)

            subprocess.run(['dpkg-deb', '-x', deb, root], check=True)
            share = root/'usr/share'
            backend = root/'usr/libexec'/package
            self.assertTrue((root/'usr/bin'/package).is_file())
            self.assertTrue((backend/'app_store_backend.py').is_file())
            self.assertTrue((backend/'store_updates.py').stat().st_mode & 0o111)
            key = share/'keyrings/cutefish-app-store-archive-keyring.asc'
            self.assertTrue(key.read_bytes().startswith(b'-----BEGIN PGP PUBLIC KEY BLOCK-----'))
            self.assertNotIn(b'PRIVATE KEY', key.read_bytes())
            self.assertFalse((root/'etc/apt').exists())
            subprocess.run(['dpkg-deb', '-e', deb, root/'control'], check=True)
            self.assertTrue((root/'control/prerm').stat().st_mode & 0o111)
            brand = json.loads((share/package/'branding.json').read_text())
            self.assertEqual(brand['display_name'], 'App Store')
            self.assertEqual(brand['sidebar_name'], 'App Store')
            self.assertEqual(brand['icon'], app_id)
            self.assertTrue((share/'icons/hicolor/scalable/apps'/(app_id+'.svg')).is_file())
            metadata = ET.parse(share/'metainfo'/(app_id+'.metainfo.xml'))
            release = metadata.find('releases/release')
            self.assertEqual(release.get('version'), field('Version'))
            self.assertEqual(release.findtext('description/p'), brand['release_notes'])
            description = ' '.join(field('Description').split())
            self.assertIn("What's new in " + field('Version') + " " + brand['release_notes'], description)
            self.assertEqual(metadata.findtext('name'), 'App Store')
            self.assertEqual(metadata.findtext('id'), app_id)
            self.assertEqual(metadata.findtext('provides/binary'), package)
            self.assertEqual(metadata.findtext('launchable'), app_id+'.desktop')
            desktop = configparser.ConfigParser(interpolation=None)
            desktop.read(share/'applications'/(app_id+'.desktop'))
            self.assertEqual(desktop['Desktop Entry']['Name'], 'App Store')
            self.assertEqual(desktop['Desktop Entry']['Icon'], app_id)
            self.assertEqual(desktop['Desktop Entry']['Exec'], package+' %f')
            self.assertEqual(desktop['Desktop Action Updates']['Exec'], package+' --updates')
            monitor = configparser.ConfigParser(interpolation=None)
            monitor.read(root/'etc/xdg/autostart'/(app_id+'.UpdateMonitor.desktop'))
            for key in ('Exec', 'TryExec'):
                self.assertEqual(root/monitor['Desktop Entry'][key].lstrip('/'), backend/'update_indicator.py')
            self.assertTrue((backend/'update_indicator.py').is_file())

    def test_wrong_installation_prefix_is_rejected(self):
        result = self.check('wrong-prefix')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('incorrect compiled installation path', result.stderr)

    def test_nord_preview_requires_a_nord_binary(self):
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.root/'shared'), '--nord-preview'],
                                cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('staged private runtime', result.stderr)
        self.assertEqual(list(self.root.glob('*.deb')), [])

    def test_wrong_architecture_is_rejected(self):
        binary = self.root/'shared'
        machine = int.from_bytes(binary.read_bytes()[18:20], 'little')
        wrong = 'arm64' if machine == 62 else 'amd64'
        result = subprocess.run([sys.executable, str(SCRIPT), str(binary),
                                 '--architecture', wrong, '--check-only'],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Architecture mismatch', result.stderr)
    def test_static_runtime_is_rejected(self):
        result=self.check('static');self.assertNotEqual(result.returncode,0)
        self.assertIn('link directly to shared libstdc++',result.stderr)
    def test_missing_runtime_library_is_rejected(self):
        result=self.check('missing-lib');self.assertNotEqual(result.returncode,0)
        self.assertIn('not found',result.stderr)
    def test_unresolved_shared_library_symbol_is_rejected(self):
        result=self.check('unresolved');self.assertNotEqual(result.returncode,0)
        self.assertIn('undefined symbol:',result.stderr)

if __name__=='__main__':unittest.main()
