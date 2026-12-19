# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Build the independent role distributions with the root Apache license."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
COMPONENTS = ("consumer", "provider")


def build_package(component: str) -> bool:
    """Stage one role; Hatch requires the license inside each build root."""
    if component not in COMPONENTS:
        raise ValueError(f"unknown component: {component}")
    source = ROOT / component
    with TemporaryDirectory(prefix=f"opamp-null-{component}-") as temporary:
        staged = Path(temporary) / component
        staged.mkdir()
        for name in ("pyproject.toml", "README.md"):
            shutil.copy2(source / name, staged / name)
        shutil.copytree(source / "src", staged / "src")
        shutil.copy2(ROOT / "LICENSE", staged / "LICENSE")
        command = ("uv", "build", str(staged), "--out-dir", str(ROOT / "dist" / component))
        return subprocess.run(command, cwd=ROOT, check=False).returncode == 0


def main() -> int:
    """Build both role wheels and source distributions."""
    for component in COMPONENTS:
        if not build_package(component):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
