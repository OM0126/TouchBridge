"""Optional, nonblocking release checks and explicit desktop downloads."""

import hashlib
import json
import platform
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

VERSION = (0, 5, 0)
REPO = "OM0126/TouchBridge"


def asset_name():
    if sys.platform == "win32":
        return "touchbridge-windows-x64.zip"
    if sys.platform == "darwin":
        return "touchbridge-macos-" + ("arm64" if platform.machine() == "arm64" else "x64") + ".zip"
    return "touchbridge-ubuntu-amd64.deb"


def find_release(releases):
    best = VERSION
    result = None
    for item in releases:
        tag = item.get("tag_name", "")
        match = re.fullmatch(r"(?:preview-|v)(\d{1,5}\.\d{1,5}\.\d{1,5})", tag)
        if not match or item.get("draft", True):
            continue
        version = tuple(map(int, match[1].split(".")))
        for file in item.get("assets", []):
            digest = file.get("digest") or ""
            if (
                version > best
                and file.get("name") == asset_name()
                and file.get("state") == "uploaded"
                and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
            ):
                best = version
                result = (tag, match[1], digest[7:])
    return result


def check():
    with urllib.request.urlopen(
        f"https://api.github.com/repos/{REPO}/releases?per_page=10", timeout=5
    ) as response:
        return find_release(json.loads(response.read(2000000)))


def download(release, directory: Path) -> Path:
    tag, version, digest = release
    url = f"https://github.com/{REPO}/releases/download/{tag}/{asset_name()}"
    path = Path(tempfile.mkdtemp(prefix=f"TouchBridge-{version}-", dir=directory)) / asset_name()
    hash_ = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=30) as response, path.open("xb") as out:
        while chunk := response.read(65536):
            if out.tell() + len(chunk) > 350_000_000:
                raise ValueError("Unexpected file size")
            hash_.update(chunk)
            out.write(chunk)
    if hash_.hexdigest() != digest:
        path.unlink()
        raise ValueError("Incorrect checksum")
    return path
