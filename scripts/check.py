# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Run lock, lint, installed-core tests, and role builds.

After ``uv sync --locked``, install compatible core and null role wheels into
the local environment. See docs/testing.md for the exact development commands.
"""

from __future__ import annotations

import subprocess
import sys

from build_packages import ROOT
from build_packages import main as build_main
from verify_wheels import verify_wheels

SOURCE_PATHS = ("scripts", "consumer/src", "provider/src")
CHECKS = (
    ("lock", ("uv", "lock", "--check")),
    ("ruff", (sys.executable, "-m", "ruff", "check", *SOURCE_PATHS, "tests")),
    ("pylint", (sys.executable, "-m", "pylint", *SOURCE_PATHS)),
    ("pytest", (sys.executable, "-m", "pytest", "tests")),
)


def main() -> int:
    """Run every required check and stop at the first failure."""
    for label, command in CHECKS:
        print(f"== {label} ==", flush=True)
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            return result.returncode
    if build_main():
        return 1
    verify_wheels()
    return 0


if __name__ == "__main__":
    sys.exit(main())
