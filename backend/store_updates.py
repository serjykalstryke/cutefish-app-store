#!/usr/bin/python3 -I
# SPDX-License-Identifier: BSD-3-Clause
"""Manage only the two fixed APT files for App Store's optional update source."""
import fcntl
import os
from pathlib import Path
import stat
import sys
import tempfile

ADMIN_UID = 0
KEYRING = Path('/usr/share/keyrings/cutefish-app-store-archive-keyring.asc')
SOURCE = Path('/etc/apt/sources.list.d/cutefish-app-store.sources')
PREFERENCES = Path('/etc/apt/preferences.d/cutefish-app-store.pref')
HOST = 'serjykalstryke.github.io'
URL = f'https://{HOST}/cutefish-app-store/apt'
SOURCE_DATA = f"""Types: deb
URIs: {URL}
Suites: stable
Components: main
Architectures: amd64 arm64
Signed-By: {KEYRING}
""".encode()
PIN_DATA = f"""Package: cutefish-app-store
Pin: origin "{HOST}"
Pin-Priority: 100

Package: *
Pin: origin "{HOST}"
Pin-Priority: -1
""".encode()


def check_path(path, directory=False):
    info = path.lstat()
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected_type(info.st_mode) or info.st_uid != ADMIN_UID or info.st_mode & 0o022:
        raise ValueError(f'Expected an administrator-owned {"directory" if directory else "file"} at {path}.')


def managed_file(path, contents):
    try:
        check_path(path)
    except FileNotFoundError:
        return False
    if path.read_bytes() != contents:
        raise ValueError(f'{path} was modified outside App Store. Ask your administrator to review it.')
    return True


def status():
    try:
        source = managed_file(SOURCE, SOURCE_DATA)
        pins = managed_file(PREFERENCES, PIN_DATA)
        try:
            check_path(KEYRING)
        except (OSError, ValueError):
            if source or pins:
                return dict(enabled=False, incomplete=True)
            raise
        return dict(enabled=source and pins, incomplete=source != pins)
    except (OSError, ValueError) as error:
        return dict(error=str(error))


def create(path, contents):
    # Publish a complete regular file without replacing any existing path.
    with tempfile.NamedTemporaryFile(dir=path.parent) as temporary:
        temporary.write(contents)
        temporary.flush()
        os.fchmod(temporary.fileno(), 0o644)
        os.fsync(temporary.fileno())
        os.link(temporary.name, path)


def configure(enable):
    for directory in (SOURCE.parent.parent, SOURCE.parent, PREFERENCES.parent):
        check_path(directory, directory=True)
    # Serialize helper invocations, including a concurrent package removal.
    descriptor = os.open(SOURCE.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        source = managed_file(SOURCE, SOURCE_DATA)
        pins = managed_file(PREFERENCES, PIN_DATA)
        if enable:
            check_path(KEYRING)
            if not pins:
                create(PREFERENCES, PIN_DATA)
            if not source:
                try:
                    create(SOURCE, SOURCE_DATA)
                except OSError:
                    if not pins and managed_file(PREFERENCES, PIN_DATA):
                        PREFERENCES.unlink()
                    raise
        else:
            if source:
                SOURCE.unlink()
            if pins:
                PREFERENCES.unlink()
    finally:
        os.close(descriptor)


if __name__ == '__main__':
    if os.geteuid() != 0 or sys.argv[1:] not in (['enable'], ['disable']):
        sys.exit('Administrator authorization and exactly one enable or disable action are required.')
    try:
        configure(sys.argv[1] == 'enable')
    except (ValueError, OSError) as error:
        sys.exit(str(error))
