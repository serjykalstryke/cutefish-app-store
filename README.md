<h1 align="center"><img src="data/org.cutefish.AppStore.svg" width="88" alt=""><br>AppTorv</h1>

<p align="center">
  Find, install, and update apps on Linux.<br>
  Search Debian, Flatpak, Snap, and AppImage at once.
</p>

<p align="center">
  <strong><a href="#install">Download</a></strong> ·
  <a href="docs/USAGE.md">User guide</a> ·
  <a href="docs/DEVELOPMENT.md">Build</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

![App Catalog on the Cutefish desktop, with featured apps and eight categories](docs/screenshots/catalog.png)

## Install

AppTorv [0.15.0][release] runs on Debian 13, including Cutefish.
It includes its own Nord Toolkit runtime. **Upgrading from Cutefish App Store?**
Use the existing signed update source or install the package below. Your
preferences and update settings carry over. Look for **AppTorv** in the
launcher. The package and command keep the name `cutefish-app-store`.

Run `dpkg --print-architecture` to pick your download.

| Architecture | Download for Debian 13 |
| --- | --- |
| `amd64` | [64-bit Intel or AMD (.deb)][amd64] |
| `arm64` | [64-bit ARM (.deb)][arm64] |

You can [verify the package](docs/USAGE.md#verify-a-download) with
[SHA256SUMS][checksums]. To install it, open a terminal in the download
folder and run

```sh
arch=$(dpkg --print-architecture)
sudo apt update
sudo apt install \
  "./cutefish-app-store_0.15.0_$arch.deb"
sudo apt update
```

The second `apt update` fetches the Debian app catalog and icons. Open
**AppTorv** from the application launcher or run `cutefish-app-store`.

### Keep AppTorv up to date

If you're upgrading from 0.12.1 or earlier, install this release manually once.
Choose **Enable Updates** when you open AppTorv, or enable **AppTorv Updates**
later in **Settings → Software Sources**. This adds the project's signed community
APT source for all users with administrator approval. Future releases appear under
**Installed → Check for Updates**. [How updates work](docs/USAGE.md#update-apptorv).

## Choose where an app comes from

When several catalogs offer **Krita**, AppTorv groups the choices under one
search result. Open **Software source** to compare versions. Select the Flatpak
from Flathub and click **Install** to review the access Krita requests.

| Compare sources | Review access |
| :---: | :---: |
| [![Krita listed once with Debian, Flatpak, Snap, and AppImage choices][sources]][sources] | [![Krita’s Flatpak review showing requested access and the exact build to install][review]][review] |

*Earlier interface shown in screenshots from App Center 0.7.0 on a Cutefish OS virtual machine (amd64) with live catalogs.*

AppTorv can remember a different source for each app. Set the default
order in **Settings → Preferences**, or [add Flathub and enable Snap](docs/USAGE.md#enable-flatpak-or-snap)
in **Settings → Software Sources**.

## Manage installed software

- **Installed** shows each installation separately. **Update All** reviews
  updates across sources, including system packages and runtimes hidden by filters.
- [Remove a Flatpak](docs/USAGE.md#remove-a-flatpak) to review estimated space
  savings, choose whether to keep unused runtimes and decide whether to
  delete the app’s data. Saved data is kept by default.
- **Manage Permissions** lets you review and change supported permissions for
  installed, strictly confined Snap applications.
- **Install from File** accepts local `.deb` packages and AppImages. AppImage
  downloads and updates are manual.
- **Background update checks** can run daily or weekly while you’re signed in.
  They’re off by default. You decide when to apply updates.

See the [user guide](docs/USAGE.md) for shortcuts, update history, and troubleshooting.

## Build from source on Debian 13

The native C++20 interface uses the portable Linux build of Nord Toolkit. A Python backend talks to
the system’s package services. The [development guide](docs/DEVELOPMENT.md)
covers dependencies, building a `.deb`, and running the tests.

[Report an issue](https://github.com/serjykalstryke/cutefish-app-store/issues)
or read the [contribution guidelines](CONTRIBUTING.md) and
[architecture overview](docs/ARCHITECTURE.md).

---

An independent community project by David Stinnett · [BSD 3-Clause License](LICENSE)

[release]: https://github.com/serjykalstryke/cutefish-app-store/releases/tag/v0.15.0
[amd64]: https://github.com/serjykalstryke/cutefish-app-store/releases/download/v0.15.0/cutefish-app-store_0.15.0_amd64.deb
[arm64]: https://github.com/serjykalstryke/cutefish-app-store/releases/download/v0.15.0/cutefish-app-store_0.15.0_arm64.deb
[checksums]: https://github.com/serjykalstryke/cutefish-app-store/releases/download/v0.15.0/SHA256SUMS
[sources]: docs/screenshots/software-sources.png
[review]: docs/screenshots/install-review.png
