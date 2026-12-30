from __future__ import annotations

import json
from importlib.resources import files


def test_vendor_manifest_matches_packaged_assets():
    package = files("django_htmx")
    manifest = json.loads(package.joinpath("htmx-vendor.json").read_text())
    static = package.joinpath("static", "django_htmx")
    expected = {
        item.name
        for item in static.iterdir()
        if item.name.startswith(("htmx-", "htmax-")) and item.name.endswith(".js")
    } | {
        f"ext/{item.name}"
        for item in static.joinpath("ext").iterdir()
        if item.name.endswith(".js")
    }
    assert set(manifest) == {"2", "4"}
    assert set(manifest["2"]) | set(manifest["4"]) == expected
    assert not set(manifest["2"]) & set(manifest["4"])
    for assets in manifest.values():
        for asset in assets.values():
            prefix = f"https://unpkg.com/{asset['package']}@{asset['version']}/dist/"
            assert asset["source"].startswith(prefix)
            assert asset["license"] == "0BSD"
    assert manifest["2"]["ext/hx-sse-2.js"]["version"] == "2.2.4"
