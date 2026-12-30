# Changelog

## 0.15.0 — 2026-12-30

- Cutefish App Store is now **AppTorv**. Find the new name in the launcher
  and About page. Existing preferences and the signed update source carry over.
- The Debian 13 packages include a private Nord Toolkit runtime on amd64
  and arm64. Other applications continue to use their existing toolkits.
- Keep the familiar catalog, side panel and outline icons. AppTorv follows
  the desktop's light or dark preference when SDL reports it.

## 0.14.0 — 2026-12-30

- Review the Flatpak components to be removed and see estimated space savings
  as you change your choices.
- Remove runtimes and dependencies that the app no longer needs. You can keep
  them by clearing the checkbox. Shared and pinned runtimes stay installed.
- Keep saved data by default or choose to delete the app’s private files,
  cache and permissions for your account. App Store protects data shared by
  multiple installed copies.
- Read the release notes in the App Store package description and on the About page.

## 0.13.0 — 2026-12-29

- Enable the signed community APT source on first launch or in **Settings →
  Software Sources** to receive App Store updates alongside other Debian packages.
- Review updates individually or with **Update All**. After a successful upgrade,
  restart App Store immediately or keep working until the next launch.
- Disable the source at any time. Existing notification preferences stay unchanged.

## 0.12.1 — 2026-12-29

- Fit the window between the Cutefish panel and dock on small or scaled
  displays, including when reopening a window saved on a larger screen.
- Align the title and window controls with Cutefish Settings and Files.
- Use tabs on narrow windows and show app details below the results when
  both panes cannot fit side by side. Keep the selection and scroll position.
- Keep screenshot controls and software review actions within reach on
  shorter displays.

## 0.12.0 — 2026-12-29

- Search the local AppImageHub index without rescanning the entire catalog
  for each query.
- Preview previously discovered Snap apps while the store checks availability
  and looks for new matches. Keep matching apps together as sources respond.
- Click a screenshot in the info pane to open a larger view above the store.
  Browse with the arrow keys and press Escape to return to the same spot.

## 0.11.1 — 2026-12-29

- Widen the app info pane from 412 to 560 pixels at the default window size.
  It adapts between 412 and 600 pixels as you resize the window.
- Show larger screenshot previews while keeping search results visible.
  You can switch apps without losing your place in the list.

## 0.11.0 — 2026-12-28

- Show cached featured apps on repeat launches while Debian and Flatpak refresh.
  Update matching cards in place to preserve your position in the carousel.
- Preview Debian and Flatpak desktop apps from a local search index while
  live searches run. Snap and AppImage results still come from live searches.
- Keep your selected preview open when the matching live result arrives.
  Install and Open become available only after a source confirms the app.
- Limit the index to 64 MiB and rebuild it during discovery when catalogs
  change or the index expires. Searches still work if the index is unavailable.

## 0.10.0 — 2026-12-28

### Performance

- Persist parsed AppStream metadata across application launches.
- Invalidate cached metadata when its source changes.
- Bound metadata cache storage and reclaim expired entries.
- Run independent Debian and Flatpak catalog operations concurrently.
- Load featured application providers concurrently.
- Reduce search debounce from 450 ms to 250 ms.
- Avoid redundant catalog rendering and detail requests.
- Improve cancellation of background catalog and artwork requests.
- Add opt-in backend performance diagnostics.

### Reliability

- Reject packages built with incorrect installation paths.
- Expand cache, concurrency, search and packaging regression coverage.
- Preserve existing package identities, provider support and search ranking.

### Validation

Controlled Debian 13 benchmarks measured approximately:

- 47.5% lower Flatpak search latency.
- 34.7% lower Debian search latency.
- 62.3% lower warm featured application loading latency.

The optimized application was also validated interactively
in the Cutefish desktop VM.


## 0.9.2 — 2026-12-27

- Add a subtle divider between the translucent sidebar and the main content.
  It matches other Cutefish apps and adapts to the theme and display scale.

## 0.9.1 — 2026-12-27

### Improvements

- Display progressive search results as software sources respond.
- Allow application selection while search and details are loading.
- Improve cancellation of outdated search and detail requests.
- Preserve unified application cards and remembered source selections.
- Add native translucent sidebar styling with compositor-backed blur.

## 0.9.0 — 2026-12-27

- Rename Cutefish App Center to **App Store**. The package and executable are now
  `cutefish-app-store`, and the desktop ID is `org.cutefish.AppStore`.
- Preserve existing preferences, update history and Debian source backups.
  Update imported AppImage paths and launchers for the new application ID.

## 0.8.0 — 2026-12-22

- Provide native AMD64 and ARM64 Debian installers.
- Add account-specific Flatpak sandbox permission management.
- Unify Snap and Flatpak permission controls using native toggle switches.
- Support read-only and read/write Flatpak filesystem access.
- Default newly enabled filesystem permissions to read-only.
- Allow confirmed resets of application-specific Flatpak overrides.
- Verify effective Flatpak permission changes and reject stale permission states.

- Automatically initialize Snap services after installing Snap support.
- Allow recovery of installed but unavailable Snap support without reinstallation.
- Distinguish installed providers from stale service sockets.
- Display Snap version and partial confinement warnings.
- Standardize Flatpak and Snap provider action placement.
- Add regression coverage for provider initialization and recovery.

- Add permission management for installed, strictly confined Snap applications.
- Verify permission changes through snapd and recover gracefully from authorization failures.
- Keep catalog navigation responsive during individual Snap transactions and display measured task progress.
- Fix application launching by isolating launched processes from backend communication streams.
- Add backend and native regression coverage for permission management and application launching.

## 0.7.0 — 2026-11-24

- Add opt-in daily or weekly checks for Debian, Flatpak and Snap while signed in to Cutefish. Installed shows when the last check ran and when results are incomplete.
- Show the available update count in the Cutefish top bar. Clicking it opens Installed directly to the most recently checked updates while loading the current list.
- Keep a local history of individual updates and Update All, including partial results, skipped sources, interruptions and restart notices. Check again from the history before reviewing a retry.

## 0.6.1 — 2026-11-24

- Restore startup on the November 23 Cutefish toolkit by rebuilding against the current C++ interface. The Debian package now requires that toolkit revision or newer.

## 0.6.0 — 2026-11-10

- Add saved Stable/Beta catalog selectors for Flatpak and Snap; filter alternatives before application grouping and preserve every installed/update target.
- Collapse configured stable/beta Flathub pairs into one visible source per scope, following the catalog selector while retaining both remotes for installed software.
- Verify real Snap beta channels, versions and revisions with bounded cached lookups, without falling back to stable when beta is unavailable.
- Add reviewed Debian Stable, Testing and Unstable archive selection and restoration of the original source configuration. A fixed Polkit-authorized helper backs up and journals source edits, keeps third-party entries, rejects stale/custom/externally changed configuration, and never installs packages. Package upgrades remain separately reviewed.

## 0.5.0 — 2026-11-10

- Add Software Sources in Settings: inspect provider status, review enabling/disabling configured Debian repositories, and install missing Flatpak/Snap support through PackageKit.
- Manage Flatpak remotes separately for the current account and system, with signed HTTPS repository imports, stable/beta Flathub presets, enable/disable, and removal of unused sources.
- Add published Snap track/channel choices to application details, review exact revisions and confinement, apply channel changes, and verify the resulting tracking channel.
- Recheck source state and signed repository contents before committing a reviewed change. Preserve installed software when sources are disabled and protect remotes used by apps or runtimes.

## 0.4.0 — 2026-11-08

- Add Settings in the sidebar and application menu, with Ctrl+, to configure preferred application format order.
- Persist exact per-app source choices across sessions, with controls to forget one app, clear saved choices, disable remembering, and restore defaults.
- Prefer existing installations unless an explicit remembered choice is available, and fall back to installed/preferred formats when a saved choice is unavailable. Management and updates keep their exact installed targets.
- Store preferences as a private, atomically replaced JSON file, report read/write failures, and isolate native-test settings from the user’s preferences.

## 0.3.6 — 2026-11-08

- Keep the featured app’s display name as the page heading when opening a recommendation, including after source changes and Reload.
- Return to Search Results when the query changes and preserve Back to App Catalog.

## 0.3.5 — 2026-11-08

- Rename the sidebar and View menu entry to Catalog and the landing heading to App Catalog.
- Give category results their own section headings, preserved through source changes and Reload. New text searches show Search Results.
- Add Back beside result headings, in the View menu and through Alt+Left, returning to App Catalog with query and source filters cleared.
- Cancel pending search debounces when navigating so they cannot reopen results after returning.

## 0.3.4 — 2026-11-08

- Render sidebar, category and local-file interface icons with the live Cutefish text palette for light and dark appearances.
- Supply consistent symbolic category artwork, independent of installed icon-theme coverage, while retaining original application logos.
- Add native rendering checks that switch the same view between light and dark themes and verify every interface glyph.

## 0.3.3 — 2026-11-06

- List Debian updates only when the offered version is newer than the installed package for that architecture.
- Reject empty Debian update reviews and verify the installed versions before marking a single update or Update All group complete.
- Keep Debian package versions distinct from catalog release labels.

## 0.3.2 — 2026-11-06

- Show each source in the Update All progress window, with authentication, download and apply phases when reported by the provider.
- Keep completion, failures, skipped sources and restart notices together in the result. Refresh the installed inventory when the result closes.
- Resolve Flatpak updates from the remote transaction so a pending update appears in review even when the local commit is already deployed. Compare resolved operations with the approved review before applying.

## 0.3.1 — 2026-11-06

- Present one search entry per application across Debian, Flatpak, Snap and AppImage, with available formats listed on the card.
- Extend identity matching with desktop/common catalog IDs and unambiguous exact name/package aliases, while keeping unrelated namesakes and distinct editions separate.
- Add installation status to source choices, favor existing installations, and remember the selected source during the session.
- Keep the application title stable while source-specific metadata, versions and actions change; preserve every exact installation target.
- Apply search limits to application groups so included apps retain all their source choices.
- Add cross-provider grouping and native source-switching regressions.

## 0.3.0 — 2026-11-05

- Combine Installed and Updates into one panel, with update rows first, application-only defaults, All software and Updates only filters.
- Identify desktop apps from catalog metadata and visible launchers, keeping libraries, services and runtimes accessible without cluttering the default list.
- Add Update All for every configured source, including Debian system packages, Flatpak runtimes and Snap bases, with a full review independent of list filters.
- Use libflatpak for structured update inventory and reviewed update transactions, including exact commits and related runtime changes.
- Recheck plans before modification, preserve held/protected packages, stop later sources after a failure, and report completed changes and restart requirements.
- Check updates separately in the background and keep installed software usable when an update source is unavailable.

## 0.2.3 — 2026-11-05

- Rebuild with Debian's installed compiler and shared C++ runtime to fix the launch failure after the Cutefish toolkit update.
- Refuse packaging when the binary lacks a direct shared C++ runtime dependency, has missing libraries, or has unresolved runtime symbols.
- Document clean rebuilds after toolkit changes and add packaging regression checks.

## 0.2.2 — 2026-11-04

- Show Snap Store and AppImageHub icons before installation with a separate asynchronous loader for visible result rows.
- Cache validated artwork, reuse offline copies, and read installed Snap icons through snapd's local endpoint. Imported AppImage artwork remains unchanged.
- Cancel outdated icon requests on navigation and limit concurrent work; missing artwork does not block search or software operations.

## 0.2.1 — 2026-11-04

- Read Debian's AppStream/DEP-11 YAML catalogs using libappstream and show cached repository icons before installation, including search, details, Discover and Updates.
- Include the standard AppStream and APT icon-cache dependencies; document the initial metadata refresh.
- Keep APT package identity and generic artwork fallback when catalogs or app icons are unavailable.

## 0.2.0 — 2026-11-04

- Rename the app, repository, binary, package, desktop ID, artwork and data paths to Cutefish App Center.
- Add an upgrade path from cutefish-store and migrate validated AppImage imports, artwork paths and generated launchers without touching original downloads.
- Rework Discover into a manual featured-app carousel and category grid, populated from configured catalogs.
- Retain the search-and-details split view when selecting featured apps or categories.
- Add dedicated Install from File and About sidebar pages; About credits David Stinnett.
- Remove feature-list copy, local-file instructions and catalog refresh controls from Discover; refresh controls remain under Updates and the Software menu.
- Add coverage for featured availability, all categories, migration, carousel navigation and file-drop review.

## 0.1.4 — 2026-11-04

- Add on-demand app details with publisher, full descriptions, versions, license and project website where sources provide them.
- Show catalog icons and a cached screenshot gallery with navigation and an enlarged viewer. Preserve usable app details when artwork is offline.
- Add Open for installed desktop apps, bound to their selected package, Flatpak scope/ref, Snap launcher or managed AppImage launcher.
- Export the application-name, File, View, Software and Help menus to Cutefish's universal menu, with working keyboard shortcuts.
- Extend the sidebar to the top of the window and remove its internal corner radius.
- Add metadata/artwork/launcher regressions and a native details test covering source changes, Open dispatch, gallery, menu registration and sidebar placement.

## 0.1.3 — 2026-11-04

- Rank search results by relevance before limiting them, with exact app/package names first.
- Recognize browser, editor and player category queries and aliases using provider metadata.
- Search cached Flatpak AppStream categories/keywords, including legacy desktop components, while retaining exact remote, scope, branch and architecture.
- Search Debian summaries as well as names, with optional AppStream XML enrichment.
- Filter incidental description matches and helper packages from category searches; prefer stable desktop apps over launchers and experimental builds.
- Make Discover shortcuts perform real category searches and show that results are ranked.
- Add search regression coverage and extend the native UI smoke test to verify browser discovery.

## 0.1.2 — 2026-11-04

- Read type-2 AppImage desktop metadata and PNG/SVG artwork without executing the image.
- Refresh metadata for existing imports, including names, categories and window matching.
- Document source builds, uninstalled runs, tests and local Debian packaging.
- Recommend Debian 13's `libfuse2t64` AppImage compatibility library during store installation. FUSE 3 alone does not provide `libfuse.so.2` required by older AppImage runtimes.
- Desktop testing confirmed Flatpak Firefox installation, AppImage catalog/download handoff, and application removal.

## 0.1.1 — 2026-11-04

- Fix Flatpak install review: use supported remote metadata and show Context
  and bus-access declarations. Reject runtime metadata as an app.
- Filter Flatpak discovery through actual app refs, excluding plugins/runtimes.
- Add AppImageHub catalog search with a 24-hour metadata cache and explicit
  download-page handoff. Local import remains a separate review step.
- Add a Cutefish-style store icon, wired into the launcher/dock and sidebar.
- Add native window/sidebar branding configuration for NordOS packaging.
- Add contribution notes and Debian 13 backend CI.

## 0.1.0 — 2026-11-04

- Initial native Cutefish store prototype with Debian/Flatpak/Snap providers,
  dependency reviews and local Debian/AppImage file handling.
- Desktop user confirmed native Debian and Snap application installation.
