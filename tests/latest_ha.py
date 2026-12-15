"""Print the newest Home Assistant release on PyPI for a channel.

    python tests/latest_ha.py stable   # newest release, e.g. 2026.12.2
    python tests/latest_ha.py beta     # newest beta if it is newer, else stable

The Tests workflow installs pytest-homeassistant at exactly this version.
That package is published by Home Assistant together with each release and
beta, so the suite always runs against the newest Home Assistant. The version
is read from the homeassistant package, not from pytest-homeassistant: if the
test package ever stops being published, pip cannot find the version and the
workflow fails instead of silently testing an old release, which is what
happened with pytest-homeassistant-custom-component after 2026.10.4.

Standard library only, since it runs before anything is installed.
"""

import json
import re
import sys
import urllib.request

PYPI_URL = "https://pypi.org/pypi/homeassistant/json"
# 2026.12.2 or 2027.1.0b3; dev builds are not on PyPI
VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:b(\d+))?$")


def sort_key(version: str) -> tuple[int, int, int, float]:
    year, month, patch, beta = VERSION.match(version).groups()
    # A release sorts after all of its betas
    return (int(year), int(month), int(patch), int(beta) if beta else float("inf"))


def newest(releases: dict, channel: str) -> str:
    candidates = [
        version
        for version, files in releases.items()
        if VERSION.match(version)
        and files
        and not all(f.get("yanked") for f in files)
        and (channel == "beta" or "b" not in version)
    ]
    return max(candidates, key=sort_key)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("stable", "beta"):
        sys.exit("usage: latest_ha.py stable|beta")
    request = urllib.request.Request(PYPI_URL, headers={"User-Agent": "ebeco-ci"})
    with urllib.request.urlopen(request, timeout=30) as response:
        releases = json.load(response)["releases"]
    print(newest(releases, sys.argv[1]))


if __name__ == "__main__":
    main()
