"""Stage only installed runtime dependencies listed by their wheel manifests."""

import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def stage(output: Path) -> None:
    visited = set()
    pending = [Requirement("touchbridge[gui]")]
    while pending:
        req = pending.pop()
        key = canonicalize_name(req.name), frozenset(req.extras)
        if key in visited:
            continue
        visited.add(key)
        dist = distribution(req.name)
        if dist.version not in req.specifier and str(req.specifier):
            raise ValueError(f"Unexpected version of {req.name}")
        for dep in map(Requirement, dist.requires or []):
            if not dep.marker or any(dep.marker.evaluate({"extra": e}) for e in req.extras | {""}):
                pending.append(dep)
        if key[0] == "touchbridge":
            continue
        for file in dist.files or []:
            if file.is_absolute() or ".." in file.parts or "__pycache__" in file.parts:
                continue
            if file.name in ("direct_url.json", "RECORD") or file.suffix == ".pyc":
                continue
            dst = output / file
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file.locate(), dst)
    shutil.copytree(
        "desktop/touchbridge", output / "touchbridge", ignore=shutil.ignore_patterns("__pycache__")
    )


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
