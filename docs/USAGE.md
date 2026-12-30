# Using AppTorv

[Install AppTorv](../README.md#install) · [Software sources](SOURCES.md) ·
[Keyboard shortcuts](#keyboard-shortcuts) · [Troubleshooting](#troubleshooting)

## Verify a download

Before installing, save the `.deb` and `SHA256SUMS` from the
[same release](https://github.com/serjykalstryke/cutefish-app-store/releases)
in one folder. Open a terminal there and run

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

Look for your package’s exact filename followed by `OK`. The command skips
the package for the other architecture if you didn’t download it. If your file
is missing from the output or the check fails, download both files again
before continuing.

## Update AppTorv

If you enabled the signed source in Cutefish App Store 0.13 or 0.14, check for updates there. After upgrading, open **AppTorv**. The existing source stays enabled.

1. Install 0.15.0 or newer from the [release page](https://github.com/serjykalstryke/cutefish-app-store/releases/latest).
2. Open AppTorv normally. Choose **Enable Updates** and approve the administrator prompt.
   **Not Now** keeps the community source off. You can decide later under
   **Settings → Software Sources → AppTorv Updates**.
3. Choose **Installed → Check for Updates** for subsequent releases.
   Use **Update** on AppTorv or include it in **Update All**. Review and approve
   the changes. Choose **Restart AppTorv** after installation or **Later** to
   use the new version next time you open it.

Enabling the source runs an initial check. [Daily or weekly checks](#schedule-checks)
remain optional. AppTorv does not automatically install updates. Other system
package tools can also see the source and follow their own update policies.

To stop receiving community releases, choose **Disable…** under **AppTorv Updates**.
This keeps the installed version and your preferences. The
[source and trust settings](SOURCES.md#app-store-updates) apply to all users.

## Find and install an app

In a narrow window, the sidebar moves to a row of tabs at the top.
App details appear below the results when the two panes no longer fit
side by side. You can scroll each pane independently and select another
app without leaving your search.

1. Open **Catalog** and search by name or category. Try `Krita` for a specific
   app or `image editors` to compare alternatives. Results under **Checking
   availability…** are local previews of Debian, Flatpak, AppImage and previously
   found Snap apps. You can select a preview while its source confirms the app.
2. Select a result. When the catalogs identify the same app, **Software source**
   lists its available formats together. Switch sources to see the version,
   publisher, screenshots, and installation status each one provides.
   Click a screenshot to enlarge it over the store. Use the arrows to browse
   and press `Esc` to return to the same screenshot in the info pane.
3. Select **Install** to [review the proposed changes](screenshots/install-review.png).
   Check the source and any permissions or dependencies listed. Choose **Cancel**
   to go back or confirm the installation. The desktop may ask for authorization.
4. Open the app from the launcher or use **Open** on its details page. Libraries
   and services without a launcher won’t have an **Open** button.

For AppImages, **Open download page…** opens the AppImageHub listing in
your browser. Follow the publisher’s download link, then
[import the file](#install-a-local-file).

### Enable Flatpak or Snap

Open **Settings → Software Sources**. If support is missing, choose
**Install Flatpak Support** or **Install Snap Support** and review the change.

- **Flatpak** — To add Flathub, choose **Add Flatpak Source… → Flathub (stable)**,
  then **Only my account** or **All users**. Select **Review Source**, check
  the address and scope, then **Apply Source Change**. Use
  **Software → Refresh Flatpak Catalog** in the top bar to load the listings.
- **Snap** — If the service is stopped, select **Start Snap Support**. The
  **Release channel** menu on an app’s details page lists the channels its
  publisher offers. Use **Change Channel** to review a switch for an installed snap.

See [software sources and release channels](SOURCES.md) for custom Flatpak
repositories, beta catalogs, and system-wide Debian repository changes.

### Choose a default source

In **Settings → Preferences**, move your preferred format to the top of
**Preferred application formats**. For example, put Flatpak first for new
apps, then choose Debian just for Krita. With **Remember source choices
between sessions** enabled, AppTorv remembers that exception.

AppTorv uses a saved choice when available, then an existing installation,
then your preferred format order. **Use Default Source** clears one app’s
exception. Changing the order leaves installed copies and their update sources
in place. See [how preferences are stored](PREFERENCES.md).

## Remove a Flatpak

Under **Installed**, select the installation you want to remove and choose
**Remove**. Check whether the installation is for your account or all users.
The review lists the app and components that Flatpak removes with it.

- **Remove unused runtimes and dependencies** is selected when the removal
  leaves dependencies unused. Clear it if you plan to reuse them. Shared and
  pinned runtimes and previously unused dependencies are left alone.
- **Delete application data and settings** starts off. Select it to permanently
  delete the app’s private files under `~/.var/app/<app-id>`, including local
  saves and cache, and reset its permissions for your account. This leaves
  documents outside that folder and other users’ settings alone. The option
  is disabled if another installed copy shares the data, the app is running,
  or AppTorv can’t verify that clearing the data is safe.

Review the estimated savings, then choose **Remove** or **Remove and Delete
Data**. Shared files can reduce the space you actually recover.

## Install a local file

Drag a trusted `.deb` or AppImage into the window, or open **Install from File**
and select **Choose File…**. Review the proposed changes before confirming.
You can also pass a file path from a terminal.

```sh
cutefish-app-store ~/Downloads/example.deb
cutefish-app-store ~/Downloads/Example.AppImage
```

AppTorv copies an imported AppImage into your personal library and creates
a launcher. Removing it deletes the managed copy and launcher and keeps the
original download and app data. Check the publisher’s site for updates.

## Manage apps and updates

**Installed** lists each installation separately. If you installed both the
Debian and Flatpak versions of an app, check the source before choosing
**Open**, **Update**, or **Remove**.

1. Choose **Check for Updates** to refresh the configured sources.
2. Select **All software** to include libraries, services, and runtimes.
   Choose **Updates only** to hide entries that are already current.
3. Use **Update** for a single item. **Update All** includes eligible system
   packages, Flatpak runtimes, and Snap components even when a filter hides
   them. Review the full list before selecting **Apply Updates**.

Debian reviews show the changes PackageKit proposes. Flatpak updates include
required runtime changes. [Flatpak removals](#remove-a-flatpak) show required
components and optional cleanup. Flatpak installs may omit dependencies from
the preview. Snap resolves supporting components when the operation starts.

### Manage Snap permissions

Open an installed Snap application's details page and select
**Manage Permissions…** to review its supported permissions.

Use the switches to enable or disable access to resources such as
the camera, microphone, home directory, and external storage.
Approve any administrator authorization requested by the desktop.

AppTorv verifies each change with snapd before displaying the
updated state. Select **Reload** to retrieve the current permissions.

Permission management is available for strictly confined Snaps.
System integration interfaces are excluded from the controls.
Permissions requiring an explicit choice between multiple interface
slots cannot currently be changed through this dialog.

### Snap transaction progress

Individual Snap installations, updates, and removals display progress
while allowing continued catalog navigation. Progress reflects the
active snapd task when measurable information is available.

Other software modifications remain unavailable until the active
transaction finishes. Installed software information is refreshed
after completion.

### Schedule checks

In **Settings → Preferences → Background update checks**, choose **Daily**
or **Weekly** on Cutefish. The default is **Off**. After first installing AppTorv,
sign out and back in to start the session monitor. It checks while you’re
signed in, even when the window is closed. Checks alone never install updates.
Snap’s own automatic refresh schedule is separate.

Click the update count in the top bar or run `cutefish-app-store --updates`
to see available updates.

### Recover from an interrupted update

Open **Installed → Update History** to see up to 40 recent update attempts made
through AppTorv for your account. If one source fails, earlier changes
can remain installed and later sources may be skipped. Check which changes
finished and whether you need to restart. Select **Check for Updates** again
to review what still needs attention.

## Keyboard shortcuts

| Action | Shortcut |
| --- | --- |
| Focus search | `Ctrl+F` |
| Return to App Catalog and clear the search | `Alt+Left` |
| Browse enlarged screenshots | `Left` or `Right` |
| Close the screenshot viewer | `Esc` |
| Choose a local file | `Ctrl+O` |
| Reload the current view | `Ctrl+R` |
| Open Settings | `Ctrl+,` |
| Quit | `Ctrl+Q` |

## Troubleshooting

**Debian apps or icons are missing.** Run `sudo apt update` after installing
AppTorv, then reload the catalog. Some repositories don’t publish app
artwork. Try an exact package name if a category search misses a package.

**Update All is unavailable.** Check for updates again and look for a source
error. AppTorv can show the results it has while another source is
unavailable. Resolve the error in **Settings → Software Sources** and retry.

**An AppImage reports a missing `libfuse.so.2`.** On Debian 13, install
`libfuse2t64` with `sudo apt install libfuse2t64`.

**A local build reports a symbol lookup error after a toolkit update.**
[Rebuild from source](DEVELOPMENT.md#build) in a fresh build directory with
the system compiler, then rebuild and reinstall the package.

For other problems, [report an issue](https://github.com/serjykalstryke/cutefish-app-store/issues).
Include the version from **About**, your desktop and Debian versions, the
software source, and the exact error. Remove personal details from logs first.
