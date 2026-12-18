#!/usr/bin/env uv run --script --no-project
"""
Download htmx to django_htmx/static/django_htmx/htmx-<major>.js and
htmx-<major>.min.js, plus the vendored extensions for that major version to
django_htmx/static/django_htmx/ext/<name>-<major>.js and
<name>-<major>.min.js.

For htmx 4, the htmax bundle of htmx plus popular extensions is also
downloaded, to django_htmx/static/django_htmx/htmax-4.js and
htmax-4.min.js.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

# Extensions are keyed by their htmx 4 names, as bundled in the htmx.org
# package and downloaded with the same version as htmx itself.
# Values give the standalone htmx 2 package name and version, for those
# extensions that also have htmx 2 versions:
# https://github.com/bigskysoftware/htmx-extensions
EXTENSIONS: dict[str, tuple[str, str] | None] = {
    "htmx-2-compat": None,
    "hx-browser-indicator": None,
    "hx-download": None,
    "hx-head": ("head-support", "2.0.5"),
    "hx-optimistic": None,
    "hx-preload": ("preload", "2.1.2"),
    "hx-prompt": None,
    "hx-ptag": None,
    "hx-sse": ("sse", "2.2.4"),
    "hx-targets": None,
    "hx-upsert": None,
    "hx-ws": ("ws", "2.0.4"),
}

static_dir = Path(__file__).parent.resolve() / "src/django_htmx/static/django_htmx/"
manifest_path = static_dir.parent.parent / "htmx-vendor.json"


def vendored_assets(version: str) -> dict[str, dict[str, str]]:
    """Map installed asset paths to their npm package provenance."""
    major = version.split(".")[0]
    assets: dict[str, dict[str, str]] = {}

    def add(destination: str, package: str, release: str, asset: str) -> None:
        assets[destination] = {
            "package": package,
            "version": release,
            "license": "0BSD",
            "source": f"https://unpkg.com/{package}@{release}/dist/{asset}",
        }

    for suffix in ("", ".min"):
        add(f"htmx-{major}{suffix}.js", "htmx.org", version, f"htmx{suffix}.js")
        if major == "2":
            for name, source in EXTENSIONS.items():
                if source is not None:
                    package, release = source
                    add(
                        f"ext/{name}-2{suffix}.js",
                        f"htmx-ext-{package}",
                        release,
                        f"{package}{suffix}.js",
                    )
        else:
            add(f"htmax-4{suffix}.js", "htmx.org", version, f"htmax{suffix}.js")
            for name in EXTENSIONS:
                add(
                    f"ext/{name}-4{suffix}.js",
                    "htmx.org",
                    version,
                    f"ext/{name}{suffix}.js",
                )

    return assets


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("version", help="The version of htmx to download, e.g. 2.0.4")
    args = parser.parse_args()
    major = args.version.split(".")[0]
    if major not in ("2", "4"):
        parser.error(f"Unsupported htmx major version: {major}")

    # Refresh only the downloaded major, preserving the other one's provenance.
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets = vendored_assets(args.version)
    # Stage every download before replacing any packaged asset. A failed
    # download must not leave new bytes with the old provenance.
    with TemporaryDirectory(dir=static_dir) as stage:
        staging_path = Path(stage)
        for name, asset in assets.items():
            temporary_asset = staging_path / name
            temporary_asset.parent.mkdir(parents=True, exist_ok=True)
            download_file(asset["source"], temporary_asset)
        for name in assets:
            (staging_path / name).replace(static_dir / name)

    manifest[major] = assets
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("✅")
    return 0


def download_file(url: str, destination: Path) -> None:
    print(f"{destination.name}...")
    subprocess.run(
        [
            "curl",
            "--fail",
            "--location",
            url,
            "-o",
            str(destination),
        ],
        check=True,
    )


if __name__ == "__main__":
    raise SystemExit(main())
