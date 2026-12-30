#!/usr/bin/python3
"""Package an already-built native executable without installing anything."""
import argparse
import json
import textwrap
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

def check_runtime(binary):
 """Validate the built executable against the installed system libraries."""
 binary=binary.resolve(strict=True)
 dynamic=subprocess.run(['readelf','--dynamic','--wide',str(binary)],capture_output=True,text=True,check=True).stdout
 if not re.search(r'\(NEEDED\).*\[libstdc\+\+\.so\.6\]',dynamic):
  raise SystemExit('Packaging refused: the app must link directly to shared libstdc++.so.6. Rebuild in a fresh directory with the system g++ compiler and complete development packages; do not use a partial extracted compiler toolchain.')
 env={k:v for k,v in os.environ.items() if k not in ('LD_LIBRARY_PATH','LD_PRELOAD','LD_AUDIT','LD_DEBUG')}
 env.update(LC_ALL='C',LD_BIND_NOW='1')
 runtime=subprocess.run(['ldd','-r',str(binary)],capture_output=True,text=True,env=env)
 output=runtime.stdout+runtime.stderr
 if runtime.returncode or 'not found' in output or 'undefined symbol:' in output:
  raise SystemExit('Packaging refused: runtime dependencies do not resolve against the installed system libraries. Rebuild against the current Cutefish toolkit.\n'+output.strip())
 # Packaged paths must match the executable's compiled paths.
 paths = (
  b'/usr/libexec/cutefish-app-store/app_store_backend.py',
  b'/usr/share/cutefish-app-store/branding.json',
 )
 contents = binary.read_bytes()
 for expected in paths:
  if expected + b'\x00' not in contents:
   raise SystemExit(
    'Packaging refused: incorrect compiled installation path. '
    'Expected ' + expected.decode() +
    '. Reconfigure with -DCMAKE_INSTALL_PREFIX=/usr.'
   )
 print('Runtime dependencies verified.')
 print('Compiled installation paths verified.')
 return dynamic


def stage_nord_runtime(binary, root):
    # Only package a CMake install tree. A build-tree executable can point
    # into the developer's SDK and would break as soon as it leaves that host.
    binary = binary.resolve(strict=True)
    prefix = binary.parent.parent
    private = Path('lib/cutefish-app-store')
    notices = Path('share/doc/cutefish-app-store/nord-toolkit')
    libraries = ['libnord-toolkit.so.1', 'libnord-toolkit-base.so.1']
    if binary != prefix / 'bin/cutefish-app-store' or not (prefix / notices / 'LICENSE').is_file():
        raise SystemExit('Use the installed Nord preview from the CMake staging directory.')

    dest = root / 'usr' / private
    dest.mkdir(parents=True)
    for name in libraries:
        shutil.copyfile(prefix / private / name, dest / name)
    shutil.copytree(prefix / notices, root / 'usr' / notices)

    # Use the branding selected by the same CMake build as the private runtime.
    for relative in (
        'usr/share/cutefish-app-store/branding.json',
        'usr/share/applications/org.cutefish.AppStore.desktop',
        'usr/share/metainfo/org.cutefish.AppStore.metainfo.xml',
        'usr/share/polkit-1/actions/org.cutefish.AppStore.policy',
        'etc/xdg/autostart/org.cutefish.AppStore.UpdateMonitor.desktop',
    ):
        shutil.copyfile(prefix.parent / relative, root / relative)
    brand = json.loads((root / 'usr/share/cutefish-app-store/branding.json').read_text())
    if brand.get('display_name') != 'AppTorv' or brand.get('sidebar_name') != 'AppTorv':
        raise SystemExit('Restage the AppTorv preview before packaging.')

    app = root / 'usr/bin/cutefish-app-store'
    links = subprocess.check_output(['ldd', '-r', app], text=True, stderr=subprocess.STDOUT,
                                    env=dict(PATH=os.defpath, LC_ALL='C'))
    if 'not found' in links or 'undefined symbol:' in links or 'libcutefish' in links:
        raise SystemExit('The staged Nord preview has invalid runtime dependencies.')
    for name in libraries:
        match = re.search(r'^\s*' + re.escape(name) + r' => (.+?) \(0x', links, re.M)
        if not match or Path(match[1]).resolve() != dest / name:
            raise SystemExit(f'The preview must load its private copy of {name}.')

    # Resolve system dependencies from the target Debian distribution. The
    # two private sonames are provided by this same package.
    with tempfile.TemporaryDirectory() as work:
        debian = Path(work) / 'debian'
        debian.mkdir()
        (debian / 'control').write_text('Source: cutefish-app-store\n')
        (debian / 'shlibs.local').write_text('libnord-toolkit 1 cutefish-app-store\n'
                                             'libnord-toolkit-base 1 cutefish-app-store\n')
        deps = subprocess.check_output(
            ['dpkg-shlibdeps', '-O', '-xcutefish-app-store', '-l' + str(dest), app,
             *(dest / name for name in libraries)], cwd=work, text=True).strip()
    if not deps.startswith('shlibs:Depends=') or 'libsdl3-0' not in deps or '\n' in deps:
        raise SystemExit('Failed to identify the Debian runtime dependencies.')
    return deps.removeprefix('shlibs:Depends=') + ', fonts-dejavu-core, zenity'


parser=argparse.ArgumentParser()
parser.add_argument('binary',type=Path)
parser.add_argument('--architecture',choices=('amd64','arm64'),help='Require a matching binary architecture')
parser.add_argument('--check-only',action='store_true',help='Check runtime linkage without creating a package')
parser.add_argument('--nord-preview', action='store_true', help='Package a staged Linux Nord Toolkit preview')
parser.add_argument('--output',type=Path,default=None)
args=parser.parse_args()
# ELF64 little-endian e_machine identifies the actual build target.
with args.binary.open('rb') as binary:
 header = binary.read(20)
arch = {62: 'amd64', 183: 'arm64'}.get(int.from_bytes(header[18:20], 'little'))
if len(header) != 20 or header[:6] != b'\x7fELF\x02\x01' or not arch:
 raise SystemExit('Packaging requires an amd64 or arm64 Linux ELF executable.')
if args.architecture and args.architecture != arch:
 raise SystemExit(f'Architecture mismatch: binary is {arch}, requested {args.architecture}.')

dynamic = check_runtime(args.binary)
if args.check_only:raise SystemExit(0)
if ('[libnord-toolkit.so.' in dynamic) != args.nord_preview:
    raise SystemExit('Nord binaries require --nord-preview and a staged private runtime.')
version = '0.14.0'
if args.nord_preview:
    version += '+nord1'
source=Path(__file__).resolve().parents[1]

if args.output == None:
 args.output = Path(f'cutefish-app-store_{version}_{arch}.deb')

with tempfile.TemporaryDirectory(prefix='cutefish-app-store-package-') as temp:
 root=Path(temp)
 def copy(src,dest,executable=False):
  dst=root/dest;dst.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(src,dst);dst.chmod(0o755 if executable else 0o644)
 copy(args.binary,'usr/bin/cutefish-app-store',True)
 copy(source/'backend/app_store_backend.py','usr/libexec/cutefish-app-store/app_store_backend.py',True)
 copy(source/'backend/debian_sources_helper.py','usr/libexec/cutefish-app-store/debian_sources_helper.py',True)
 copy(source/'backend/store_updates.py','usr/libexec/cutefish-app-store/store_updates.py',True)
 copy(source/'data/cutefish-app-store-archive-keyring.asc','usr/share/keyrings/cutefish-app-store-archive-keyring.asc')
 copy(source/'backend/update_indicator.py','usr/libexec/cutefish-app-store/update_indicator.py',True)
 copy(source/'backend/debian_releases.py','usr/libexec/cutefish-app-store/debian_releases.py')
 copy(source/'data/org.cutefish.AppStore.policy','usr/share/polkit-1/actions/org.cutefish.AppStore.policy')
 copy(source/'data/org.cutefish.AppStore.desktop','usr/share/applications/org.cutefish.AppStore.desktop')
 copy(source/'data/org.cutefish.AppStore.svg','usr/share/icons/hicolor/scalable/apps/org.cutefish.AppStore.svg')
 copy(source/'data/org.cutefish.AppStore.metainfo.xml','usr/share/metainfo/org.cutefish.AppStore.metainfo.xml')
 copy(source/'data/branding.json','usr/share/cutefish-app-store/branding.json')
 copy(source/'LICENSE','usr/share/doc/cutefish-app-store/copyright')
 copy(source/'README.md','usr/share/doc/cutefish-app-store/README.md')
 autostart=root/'etc/xdg/autostart/org.cutefish.AppStore.UpdateMonitor.desktop'
 autostart.parent.mkdir(parents=True)
 template=source/'data/org.cutefish.AppStore.UpdateMonitor.desktop.in'
 autostart.write_text(template.read_text().replace('@CMAKE_INSTALL_FULL_LIBEXECDIR@','/usr/libexec'))
 autostart.chmod(0o644)
 # dpkg-shlibdeps locates the package root by looking for DEBIAN.
 (root/'DEBIAN').mkdir()
 runtime = 'libc6 (>= 2.38), libgcc-s1, libstdc++6 (>= 14), cutefish-toolkit (>= 1.0~git20261123214823)'
 if args.nord_preview:
  runtime = stage_nord_runtime(args.binary, root)
 size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())//1024
 copy(source/'scripts/prerm','DEBIAN/prerm',True)
 # Existing Store versions read the candidate package description from APT.
 notes=json.loads((root/'usr/share/cutefish-app-store/branding.json').read_text())['release_notes']
 notes=textwrap.fill(notes, width=76, initial_indent=' ', subsequent_indent=' ')
 summary = 'AppTorv software manager for Linux' if args.nord_preview else 'Native software manager for the current Cutefish desktop'
 platform = 'Linux' if args.nord_preview else 'Cutefish'
 (root/'DEBIAN/control').write_text(f'''Package: cutefish-app-store
Version: {version}
Architecture: {arch}
Maintainer: App Store contributors
Provides: cutefish-app-center (= {version})
Replaces: cutefish-app-center, cutefish-store
Conflicts: cutefish-app-center, cutefish-store
Section: admin
Priority: optional
Installed-Size: {size}
Depends: {runtime}, python3, python3-gi, libglib2.0-bin, xdg-utils, xdg-user-dirs, squashfs-tools, util-linux, packagekit, libpackagekit-glib2-18, appstream (>= 1.0), gir1.2-appstream-1.0, gir1.2-flatpak-1.0 (>= 1.14), apt-config-icons, pkexec, debian-archive-keyring, ca-certificates
Recommends: flatpak, snapd, libfuse2t64
Description: {summary}
 What's new in {version}
{notes}
 .
 Find, install and update software on {platform}. Manage Debian packages,
 Flatpak and Snap apps, and locally imported AppImages.
''')
 root.chmod(0o755)
 for directory in root.rglob("*"):
  if directory.is_dir():directory.chmod(0o755)
 args.output.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(args.output)],check=True)
