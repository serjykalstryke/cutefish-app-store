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


parser=argparse.ArgumentParser()
parser.add_argument('binary',type=Path)
parser.add_argument('--architecture',choices=('amd64','arm64'),help='Require a matching binary architecture')
parser.add_argument('--check-only',action='store_true',help='Check runtime linkage without creating a package')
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

check_runtime(args.binary)
if args.check_only:raise SystemExit(0)
source=Path(__file__).resolve().parents[1]

if args.output == None:
 args.output = Path('cutefish-app-store_0.14.0_' + arch + '.deb')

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
 size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())//1024
 (root/'DEBIAN').mkdir()
 copy(source/'scripts/prerm','DEBIAN/prerm',True)
 # Existing Store versions read the candidate package description from APT.
 notes=json.loads((source/'data/branding.json').read_text())['release_notes']
 notes=textwrap.fill(notes, width=76, initial_indent=' ', subsequent_indent=' ')
 (root/'DEBIAN/control').write_text(f'''Package: cutefish-app-store
Version: 0.14.0
Architecture: {arch}
Maintainer: App Store contributors
Provides: cutefish-app-center (= 0.14.0)
Replaces: cutefish-app-center, cutefish-store
Conflicts: cutefish-app-center, cutefish-store
Section: admin
Priority: optional
Installed-Size: {size}
Depends: libc6 (>= 2.38), libgcc-s1, libstdc++6 (>= 14), cutefish-toolkit (>= 1.0~git20261123214823), python3, python3-gi, libglib2.0-bin, xdg-utils, xdg-user-dirs, squashfs-tools, util-linux, packagekit, libpackagekit-glib2-18, appstream (>= 1.0), gir1.2-appstream-1.0, gir1.2-flatpak-1.0 (>= 1.14), apt-config-icons, pkexec, debian-archive-keyring, ca-certificates
Recommends: flatpak, snapd, libfuse2t64
Description: Native software manager for the current Cutefish desktop
 What's new in 0.14.0
{notes}
 .
 Find, install and update software on Cutefish. Manage Debian packages,
 Flatpak and Snap apps, and locally imported AppImages.
''')
 root.chmod(0o755)
 for directory in root.rglob("*"):
  if directory.is_dir():directory.chmod(0o755)
 args.output.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(args.output)],check=True)
