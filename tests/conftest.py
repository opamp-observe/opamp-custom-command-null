# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Select a repository-local full OpAMP fixture before importing installed core."""

from __future__ import annotations

import os
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "fixtures" / "full-opamp.test.json"
os.environ.setdefault("OPAMP_CONFIG_PATH", str(CONFIG_PATH))
