# Building and testing AppTorv

For [AppTorv](#build-apptorv-on-linux-with-nord-toolkit), use the portable Nord Toolkit.
The optional legacy build uses Debian 13 on amd64 or arm64 with the
[Cutefish APT repository](https://github.com/cutefishos/packaging#apt-repository)
configured. The `cutefish-toolkit` package includes the headers, shared
libraries, and CMake configuration for the native C++20 interface. Use
the system compiler and run commands from the repository root after cloning.

## Publishing the community archive

Push a stable `vX.Y.Z` tag on a reviewed main commit. Wait for **Native Debian
packages** to finish. Publish exactly those two native packages alongside
`SHA256SUMS` (two sha256sum lines in amd64, arm64 order). The published release
event dispatches **Publish signed App Store repository** on `main`. If a release
is created using the workflow token, dispatch the publisher explicitly.

```sh
gh workflow run publish-apt.yml --ref main
```

The publisher checks the latest stable tag against main history. Before signing
it compares each package byte for byte with the successful tag build. The
`apt-signing` environment contains only `APT_SIGNING_SUBKEY` and permits the
`main` branch. Limit changes to workflows on that branch to trusted maintainers.
The signing subkey expires on 2028-12-29 UTC. Ship a refreshed public key
to installed clients before switching signing keys. Keep the primary key,
passphrase and revocation certificate in secure backups outside the repository.

To sign locally, set `GNUPGHOME` to the dedicated signing key directory and run
`python3 scripts/apt_repository.py X.Y.Z packages site --sign` with both verified
packages and their checksums in `packages/`. Attach `site/apt/dists/stable/InRelease`
to the release before publishing. The publisher then verifies the supplied
signature against the bundled key and reconstructs both indexes without using
the hosted subkey. A mismatch fails publication. GitHub Pages uses the
`github-pages` environment on main and serves only the public archive.

## Legacy Cutefish build

```sh
sudo apt update
sudo apt install build-essential cmake git python3 cutefish-toolkit pkg-config \
    libwayland-dev libxkbcommon-dev libegl-dev libgles-dev libsystemd-dev

git clone https://github.com/serjykalstryke/cutefish-app-store.git
cd cutefish-app-store
cmake --preset default -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
```

Use a fresh build directory after changing compilers or updating the toolkit.
If CMake cannot find `CutefishToolkit`, check that
`dpkg -L cutefish-toolkit` lists `CutefishToolkitConfig.cmake`.

To explore the interface in a Cutefish session with sample data and software
operations disabled, run `./build/cutefish-app-store --preview`.

## Legacy Cutefish package

```sh
python3 scripts/package.py build/cutefish-app-store
sudo apt install "./cutefish-app-store_0.15.0_$(dpkg --print-architecture).deb"
sudo apt update
```

When upgrading, close the old application and finish any active transactions
first. APT replaces the previous package. Sign out and back in to start the
renamed update monitor. If you pinned the old launcher, pin App Store again.

The package installs the launcher, file associations, session update monitor,
and Polkit helper for Debian release changes. The final APT refresh loads
catalog metadata and icons.

The packager reads the target architecture from the executable and checks
its runtime dependencies against the installed libraries. Pass `--check-only`
to run these checks without writing a package. The
[packaging workflow](../.github/workflows/packages.yml) builds and installs
the package on a native runner for each architecture.

For a direct development install, `sudo cmake --install build` copies the
files into the configured prefix. You’ll need to install dependencies yourself.
Use the `.deb` if you want APT to track and remove installed files.

## Build AppTorv on Linux with Nord Toolkit

The standard build still uses Cutefish Toolkit and the App Store name.
Set `APP_STORE_USE_NORD_TOOLKIT` to use the AppTorv name and
build the same frontend and native tests with the portable Nord Toolkit
and SDL3. This keeps the existing Linux backend, preferences and update source.
The Linux store selects the toolkit's flat Cutefish style, uses the system
sans-serif font and follows the desktop's light or dark mode when SDL reports
one. These choices apply only to this process. The store leaves the NordOS
appearance settings and other toolkit applications alone.

Use a **Debian 13 amd64** build environment with `dpkg-dev`, `libsdl3-dev` and the portable
Linux Nord SDK built from `58f6348fab641fc7b7d3eef1953eab4706b4b0fa`. The
original Preview 1 SDK predates the zoom cursor and window header APIs.
Set `NORD_SDK` to the SDK prefix containing `include` and `lib`.
An extracted SDK works if its system runtime dependencies are installed.

```sh
cmake -S . -B build-nord -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_INSTALL_LIBDIR=lib \
    -DCMAKE_PREFIX_PATH="$NORD_SDK" -DAPP_STORE_USE_NORD_TOOLKIT=ON \
    -DAPP_STORE_BUILD_NATIVE_TEST=ON
cmake --build build-nord --parallel 4
./build-nord/cutefish-app-store-appearance-smoke
APP_STORE_REMOVAL_FIXTURE=1 ./build-nord/cutefish-app-store-search-smoke
stage="$(mktemp -d)"
DESTDIR="$stage" cmake --install build-nord
CUTEFISH_APP_STORE_BRANDING="$PWD/build-nord/apptorv/preview.json" \
    "$stage/usr/bin/cutefish-app-store" --preview --screenshot "$stage/catalog.png"
python3 scripts/package.py "$stage/usr/bin/cutefish-app-store" --nord
```

The appearance test starts SDL offscreen to exercise desktop theme loading
and changes. Run it with `--windowed` in a desktop session to check the actual
window. Both modes save `work/appearance-fixture/desktop.png`. The ordinary
`--screenshot` option skips SDL startup.

The official AppTorv packages keep the existing package name so APT can
upgrade Cutefish App Store in place. Each package includes
the two runtime libraries under `/usr/lib/cutefish-app-store` and the SDK
license notices. An executable-relative search path isolates these libraries.
The packager checks the library paths again after copying and derives system
dependencies with `dpkg-shlibdeps`. SDK tools and Gallery stay on the builder.

For each release, check amd64 and arm64 upgrades,
real touch input, the window controls, screenshots, file selection, and
authorization in a desktop session. The Nord headless driver currently
uses a click to exercise the portrait layout. Keep the existing package
identity, signed source and repository URL available throughout the transition.

## Run from the checkout

If you installed the package above, APT has already installed its required
runtime dependencies. Otherwise, install them before using the live backend.

```sh
sudo apt install python3-gi libglib2.0-bin packagekit libpackagekit-glib2-18 xdg-utils \
    squashfs-tools util-linux appstream gir1.2-appstream-1.0 \
    gir1.2-flatpak-1.0 apt-config-icons pkexec debian-archive-keyring ca-certificates
sudo apt update
```

In a Cutefish session, run the following command to use the local backend
and branding files. **This mode can change installed software.** Use a
disposable system for installation, update, removal, and repository tests.

```sh
CUTEFISH_APP_STORE_BACKEND="$PWD/backend/app_store_backend.py" \
CUTEFISH_APP_STORE_BRANDING="$PWD/data/branding.json" \
./build/cutefish-app-store
```

## Catalog previews

The native client opts into progressive discovery and search. On first use,
discovery sends the featured cards before building a local SQLite FTS5 index.
Subsequent launches can paint those cards before either provider finishes.
The carousel updates metadata in place when the same apps remain featured.

The index lives in `$XDG_CACHE_HOME/cutefish-app-store/catalog.sqlite`
(defaulting to `~/.cache/cutefish-app-store/catalog.sqlite`). It is disposable,
limited to 64 MiB and refreshed on discovery after 24 hours or when the source
stamp changes. The stamp includes APT source and catalog paths, Flatpak
configuration, active metadata, architecture and the selected Flatpak release.
A failed read or rebuild leaves live searches available.

The Debian and Flatpak index covers desktop apps with local AppStream
metadata and an available package or exact app ref. It shortlists up to 512
candidates from names, IDs, keywords, summaries and categories. Exact matches
take priority. Two other caches in the same directory refresh independently.

- `appimage.sqlite` indexes the AppImageHub feed on its first search. The
  backend matches the index to the current feed file and its 24-hour lifetime.
  Previews use a shortlist. Final catalog searches score every candidate, and
  app details still come from the full feed. If the index is unavailable, the
  backend searches the feed directly.
- `snap-<architecture>-<release>.sqlite` keeps up to 1,024 recently discovered
  Snap listings per architecture and release for 24 hours. Every search still
  queries snapd for current matches. Install reviews verify the requested
  channel and revision with snapd.

All four sources use the same ranking and grouping rules for up to 20 preview
cards. The caches store no search queries. Only confirmed provider results
supply source choices, installed state and actions.

To check the protocol in a development VM, run the first command twice, then
search. A warm hit should emit `discover_progress` before the final result.
When a matching source is still pending, look for `search_progress` with
`completed` equal to zero. Set `CUTEFISH_APP_STORE_PROFILE=1` for timings on
stderr. Keep the normal cache directory to reuse the same index between runs.

```sh
echo '{"op":"discover","progressive":true}' | python3 backend/app_store_backend.py
echo '{"op":"list","mode":"search","query":"firefox","progressive":true}' | python3 backend/app_store_backend.py
```

## Code style

Follow the [C++ formatting rules](../.clang-format) and [editor settings](../.editorconfig).
Use four spaces, Allman braces, and one statement per line. Keep callbacks
short and extract named helpers for complex decisions. Explain ownership or
lifetime constraints when they’re easy to miss. Format changed C++ with
`clang-format` and check the diff for unrelated changes.

## Backend tests

With the build and runtime dependencies above, run the same checks as the
[Debian CI job](../.github/workflows/backend-tests.yml).

```sh
sudo apt install dbus
python3 tests/test_backend.py -v
python3 tests/test_search.py -v
python3 tests/test_appstream_cache.py -v
python3 tests/test_catalog_index.py -v
python3 tests/test_details.py -v
python3 tests/test_discover.py -v
python3 tests/test_debian_catalog.py -v
python3 tests/test_catalog_icons.py -v
python3 tests/test_packaging.py -v
python3 tests/test_management.py -v
python3 tests/test_sources.py -v
python3 tests/test_releases.py -v
dbus-run-session -- python3 tests/test_packagekit_protocol.py -v
/usr/bin/python3 tests/test_update_indicator.py -v
```

The protocol and indicator tests use private D-Bus services and do not modify the
system package database. Archive tests use `mksquashfs` and `unsquashfs` from
`squashfs-tools`. CI runs these checks on Debian 13.

## Native tests

Enable the headless test targets in the same build directory. Assertions
remain active in Release builds. Each test uses a private preferences file.

```sh
cmake --preset default -DCMAKE_BUILD_TYPE=Release -DAPP_STORE_BUILD_NATIVE_TEST=ON
cmake --build build --parallel 2
```

### Tests with sample data

These tests use local fixtures. They exercise the interface without installing
apps or changing the host’s software sources.

```sh
./build/cutefish-app-store-details-smoke
./build/cutefish-app-store-home-smoke
./build/cutefish-app-store-icons-smoke
./build/cutefish-app-store-management-smoke
./build/cutefish-app-store-search-smoke
APP_STORE_PROGRESSIVE_FIXTURE=1 ./build/cutefish-app-store-search-smoke
APP_STORE_DUPLICATE_FIXTURE=1 ./build/cutefish-app-store-search-smoke
APP_STORE_INDEX_FIXTURE=1 ./build/cutefish-app-store-search-smoke
./build/cutefish-app-store-settings-smoke
./build/cutefish-app-store-sources-smoke
./build/cutefish-app-store-releases-smoke
./build/cutefish-app-store-transaction-smoke
./build/cutefish-app-store-transaction-smoke --fail
./build/cutefish-app-store-permissions-smoke
```

| Test | Coverage | Optional live mode |
| --- | --- | --- |
| `details` | App details, screenshots, and launching | `--live` renders Firefox details |
| `home` | Navigation, categories, file drops, and light and dark themes | `--live` renders Catalog, About, and Install from File |
| `icons` | Delayed artwork, scrolling, and navigation during a request | `--snap` or `--appimage` searches that catalog |
| `management` | Filters, update reviews, cancellation, errors, and history | `--live` renders both inventory views |
| `search` | Grouped results, source selection, and stale requests | `--live` searches for Firefox |
| `settings` | Saved choices, resets, file errors, and concurrent writes | — |
| `sources` | Repository scope, provider setup, and channel reviews | — |
| `releases` | Stable and beta catalogs, cancellation of Debian release changes | — |
| `transaction` | Snap progress, navigation, mutation protection and failure recovery | — |
| `permissions` | Snap permission changes, persistence and authorization recovery | — |

### Tests with the system catalog

The inventory test uses the host’s installed packages and available apps.
It expects `snapd` in the inventory and Brave, Google Chrome, and Firefox
in the Internet category. Install Snap support and configure system-wide
Flathub with a refreshed catalog before running it.

```sh
mkdir -p work outputs
CUTEFISH_APP_STORE_BACKEND="$PWD/backend/app_store_backend.py" \
./build/cutefish-app-store-native-smoke
```

For a live mode from the table, point the test at the checkout’s backend
the same way. This example saves `outputs/app-details.png`.

```sh
CUTEFISH_APP_STORE_BACKEND="$PWD/backend/app_store_backend.py" \
./build/cutefish-app-store-details-smoke --live
```

See the [validation notes](VALIDATION.md) for past results and their limits,
and the [contribution guidelines](../CONTRIBUTING.md) before submitting a change.
