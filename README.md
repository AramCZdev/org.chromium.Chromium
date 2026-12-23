# Chromium Flatpak (prebuilt, Flatstore-independent)

This is an independent Flatpak manifest for `org.chromium.Chromium` that installs
a **precompiled** Linux Chromium release from
[ungoogled-chromium-portablelinux](https://github.com/ungoogled-software/ungoogled-chromium-portablelinux)
instead of compiling Chromium from source. Sources are pinned by SHA256.

It started as a copy of `flathub/org.chromium.Chromium` (desktop/metainfo
metadata and extension-point design) but is **independent**: it is not synced
with Flathub and does not contribute upstream. The `update-prebuilt` GitHub
Action checks for new releases daily and updates the download URLs, SHA256
checksums, and AppStream release entry here.

## Extension points

The `org.chromium.Chromium.Extension` extension point exposes extension
manifests under `extensions`, policy files under `policies/managed` and
`policies/recommended`, and native messaging host manifests under
`native-messaging-hosts`. Legacy `org.chromium.Chromium.Policy` and
`org.chromium.Chromium.NativeMessagingHost` extension points are also supported
for compatibility.

An example extension is provided under `examples/policies/google-safe-search`.

## Building

```bash
flatpak-builder --user --install-deps-from=flathub --repo=repo build-dir org.chromium.Chromium.yaml
```

No Chromium compilation takes place; only the prebuilt archive is downloaded
and installed.
