# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Verify independent wheel identities, entry points, dependencies, and license."""

from __future__ import annotations

from email.parser import Parser
from zipfile import ZipFile

from build_packages import ROOT

EXPECTED = {
    "consumer": ("opamp_null_consumer", "opamp-consumer>0.8.0", "opamp_consumer.custom_handlers"),
    "provider": ("opamp_null_provider", "opamp-server>0.8.0", "opamp_provider.custom_commands"),
}


def verify_wheels() -> None:
    """Raise when a role package leaks the other role or lacks required metadata."""
    for component, (package, dependency, group) in EXPECTED.items():
        wheels = list((ROOT / "dist" / component).glob(f"{package}-0.1.0-*.whl"))
        if len(wheels) != 1:
            raise ValueError(f"expected one {component} wheel")
        with ZipFile(wheels[0]) as archive:
            names = archive.namelist()
            metadata_path = next(name for name in names if name.endswith(".dist-info/METADATA"))
            entry_path = next(
                name for name in names if name.endswith(".dist-info/entry_points.txt")
            )
            metadata = Parser().parsestr(archive.read(metadata_path).decode())
            if metadata["Requires-Python"] != ">=3.12":
                raise ValueError(f"incorrect {component} Python requirement")
            if dependency not in metadata.get_all("Requires-Dist", []):
                raise ValueError(f"missing {component} core dependency")
            if group not in archive.read(entry_path).decode():
                raise ValueError(f"missing {component} entry point")
            if not any(name.endswith("/licenses/LICENSE") for name in names):
                raise ValueError(f"missing {component} Apache license")
            opposite = "provider" if component == "consumer" else "consumer"
            if any(name.startswith(f"opamp_null_{opposite}/") for name in names):
                raise ValueError(f"{component} wheel contains opposite role")
        sdists = list((ROOT / "dist" / component).glob(f"{package}-0.1.0.tar.gz"))
        if len(sdists) != 1:
            raise ValueError(f"expected one {component} source distribution")


if __name__ == "__main__":
    verify_wheels()
