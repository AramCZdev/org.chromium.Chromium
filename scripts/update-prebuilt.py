#!/usr/bin/env python3
"""Update org.chromium.Chromium.yaml to the latest prebuilt Chromium release.

Reads the latest release of ungoogled-software/ungoogled-chromium-portablelinux
via the GitHub API and pins the x86_64 and arm64 tarball URLs plus their
published SHA256 digests. Also adds a <release> entry to the AppStream metainfo
when the version is new.

This script only edits local files; the workflow commits the result to this
repository's main branch. It never contacts or opens PRs against Flathub.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_URL = (
    "https://api.github.com/repos/ungoogled-software/"
    "ungoogled-chromium-portablelinux/releases/latest"
)
ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "org.chromium.Chromium.yaml"
METAINFO = ROOT / "org.chromium.Chromium.metainfo.xml"


def fetch_release() -> dict:
    request = urllib.request.Request(
        API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "flatstore-chromium-updater",
        },
    )
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def pick_asset(assets: list[dict], suffix: str) -> dict:
    for asset in assets:
        name = asset.get("name", "")
        if name.endswith(suffix):
            digest = asset.get("digest") or ""
            if not digest.startswith("sha256:"):
                raise RuntimeError(f"Asset {name} has no sha256 digest")
            return {
                "url": asset["browser_download_url"],
                "sha256": digest.split(":", 1)[1],
                "name": name,
            }
    raise RuntimeError(f"Release has no asset ending in {suffix}")


def main() -> int:
    release = fetch_release()
    tag = release["tag_name"]  # e.g. 159.0.8154.112-1
    version = re.sub(r"-\d+$", "", tag)
    published_at = release.get("published_at") or datetime.now(timezone.utc).isoformat()
    date = published_at[:10]

    assets = release.get("assets", [])
    x64 = pick_asset(assets, "-x86_64_linux.tar.xz")
    arm64 = pick_asset(assets, "-arm64_linux.tar.xz")

    block = (
        "x-version-data:\n"
        f"  - &chromium_x64_url {x64['url']}\n"
        f"  - &chromium_x64_sha256 {x64['sha256']}\n"
        f"  - &chromium_arm64_url {arm64['url']}\n"
        f"  - &chromium_arm64_sha256 {arm64['sha256']}\n"
    )

    manifest_text = MANIFEST.read_text(encoding="utf-8")
    updated_manifest, count = re.subn(
        r"^x-version-data:\n(?: +[^\n]+\n)+",
        lambda _: block,
        manifest_text,
        count=1,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise RuntimeError("Could not find x-version-data block in manifest")

    manifest_changed = updated_manifest != manifest_text
    if manifest_changed:
        MANIFEST.write_text(updated_manifest, encoding="utf-8")

    metainfo_changed = False
    metainfo_text = METAINFO.read_text(encoding="utf-8")
    if f'<release version="{version}"' not in metainfo_text:
        entry = f'    <release version="{version}" date="{date}">\n      <description/>\n    </release>\n'
        updated_metainfo, count = re.subn(
            r"(?<=^  <releases>\n)",
            lambda _: entry,
            metainfo_text,
            count=1,
            flags=re.MULTILINE,
        )
        if count != 1:
            raise RuntimeError("Could not find <releases> in metainfo")
        METAINFO.write_text(updated_metainfo, encoding="utf-8")
        metainfo_changed = True

    print(f"Latest prebuilt Chromium release: {tag} ({date})")
    print(f"  x86_64: {x64['name']} sha256:{x64['sha256']}")
    print(f"  arm64:  {arm64['name']} sha256:{arm64['sha256']}")

    if not (manifest_changed or metainfo_changed):
        print("Nothing to update.")
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                out.write("changed=no\n")
        return 0

    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write("changed=yes\n")
            out.write(f"version={tag}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
