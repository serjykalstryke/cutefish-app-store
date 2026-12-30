# AppTorv on Linux and NordOS

The portable Linux store and the native NordOS software center share the
**AppTorv** display name. The current Cutefish build retains **App Store**.
The user-facing name is separate from each platform's installation identity.

| Build | Display name | Package | Application ID |
| --- | --- | --- | --- |
| Cutefish | App Store | `cutefish-app-store` | `org.cutefish.AppStore` |
| Linux with Nord Toolkit | AppTorv | `cutefish-app-store` | `org.cutefish.AppStore` |
| Native NordOS | AppTorv | `nord-software` | `org.nordos.software` |

## Linux

Follow the [preview instructions](DEVELOPMENT.md#preview-apptorv-on-linux-with-nord-toolkit)
to build the portable version. CMake prepares its launcher, AppStream metadata
and branding file together. Both Linux builds read
`/usr/share/cutefish-app-store/branding.json`. Set
`CUTEFISH_APP_STORE_BRANDING` to preview a different file.

The Linux builds replace each other. Keeping the same package and desktop IDs
preserves the existing signed APT update path, launcher shortcuts and
[preferences](PREFERENCES.md). Both use the Linux provider backend.

## Native NordOS

The [NordSoftwareCenter project](https://github.com/Nord-Software/NordSoftwareCenter)
builds the native Thor package. Its launcher and window take the display name
from the bundled branding file. NordOS discovers installed applications through
the User API. The Linux preview's APT source and other Linux providers apply
only to Linux installations.
