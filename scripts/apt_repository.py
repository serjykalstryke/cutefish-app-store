#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Build the small App Store archive or reconstruct it from a signed release."""
import argparse
from email.utils import formatdate, parsedate_to_datetime
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

PACKAGE = 'cutefish-app-store'
KEY = Path(__file__).resolve().parents[1] / 'data' / f'{PACKAGE}-archive-keyring.asc'
ARCHITECTURES = ('amd64', 'arm64')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_index(path, architecture, version):
    control = subprocess.check_output(['dpkg-deb', '--field', path]).rstrip(b'\n')
    for field, expected in [('Package', PACKAGE), ('Version', version), ('Architecture', architecture)]:
        values = re.findall(rb'^' + field.encode() + rb': (.*)$', control, re.I | re.M)
        if values != [expected.encode()]:
            raise ValueError(f'Unexpected {field} in {path.name}')
    if b'\n\n' in control or re.search(rb'^(Filename|Size|SHA256):', control, re.I | re.M):
        raise ValueError(f'Invalid control record in {path.name}')
    return control + (f'\nFilename: pool/{path.name}\nSize: {path.stat().st_size}\n'
                      f'SHA256: {digest(path)}\n\n').encode()


def generate(version, packages, site, date):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Expected a stable numeric release version')
    archive = site / 'apt'
    pool = archive / 'pool'
    pool.mkdir(parents=True)
    suite = archive / 'dists' / 'stable'
    checksums = []
    indices = []
    for arch in ARCHITECTURES:
        name = f'{PACKAGE}_{version}_{arch}.deb'
        path = pool / name
        shutil.copyfile(packages / name, path)
        checksums.append(f'{digest(path)}  {name}')
        index = suite / 'main' / f'binary-{arch}' / 'Packages'
        index.parent.mkdir(parents=True)
        index.write_bytes(package_index(path, arch, version))
        indices.append(f' {digest(index)} {index.stat().st_size} {index.relative_to(suite)}')

    if (packages / 'SHA256SUMS').read_text().splitlines() != checksums:
        raise ValueError('Release checksums do not match both packages')
    release = suite / 'Release'
    release.write_text('Origin: Cutefish App Store Community\nLabel: Cutefish App Store\n'
                       f'Suite: stable\nCodename: stable\nDate: {date}\n'
                       'Architectures: amd64 arm64\nComponents: main\nSHA256:\n'
                       + '\n'.join(indices) + '\n')
    shutil.copyfile(KEY, archive / KEY.name)
    return release


def verified_release(signature):
    # Always constrain verification to the key shipped to clients.
    with tempfile.TemporaryDirectory() as directory:
        keyring = Path(directory) / 'archive.gpg'
        subprocess.run(['gpg', '--homedir', directory, '--batch', '--dearmor',
                        '--output', keyring, KEY], check=True)
        return subprocess.check_output(['gpgv', '--homedir', directory, '--keyring', keyring,
                                        '--output', '-', signature])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('packages', type=Path, help='Directory containing both .debs and SHA256SUMS')
    parser.add_argument('site', type=Path, help='Fresh Pages output directory')
    parser.add_argument('--sign', action='store_true', help='Sign with the dedicated archive key')
    parser.add_argument('--passphrase-stdin', action='store_true')
    args = parser.parse_args()
    if args.site.exists() and any(args.site.iterdir()):
        parser.error('Choose an empty output directory')

    if args.sign:
        release = generate(args.version, args.packages, args.site, formatdate(usegmt=True))
        signature = release.with_name('InRelease')
        options = ['--pinentry-mode', 'loopback', '--passphrase-fd', '0'] if args.passphrase_stdin else []
        subprocess.run(['gpg', '--batch', *options, '--local-user', '8D9B869C88E2D539792F14983A575E420A8F478B',
                        '--digest-algo', 'SHA256', '--output', signature, '--clearsign', release], check=True)
        signed = verified_release(signature)
    else:
        signature = args.packages / 'InRelease'
        signed = verified_release(signature)
        date = re.search(rb'^Date: (.+)$', signed, re.M).group(1).decode('ascii')
        parsedate_to_datetime(date)
        release = generate(args.version, args.packages, args.site, date)
        shutil.copyfile(signature, release.with_name('InRelease'))

    if signed != release.read_bytes():
        raise ValueError('The signed index does not match the release packages')


if __name__ == '__main__':
    main()
