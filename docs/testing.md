<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Testing

The local check runs the lock check, Ruff, Pylint, pytest with branch coverage, both wheel/sdist builds, and artifact metadata verification. The tests import installed extension wheels and actual core packages. An isolated development run may build core wheels from an **explicit** core checkout path; this path is a test input and is never recorded as a runtime dependency.

```powershell
uv sync --locked
uv build --wheel <core-checkout>/shared --out-dir <temporary-core-wheel-dir>
uv build --wheel <core-checkout>/consumer --out-dir <temporary-core-wheel-dir>
uv build --wheel <core-checkout>/provider --out-dir <temporary-core-wheel-dir>
uv run --locked python scripts/build_packages.py
uv pip install --python .venv/Scripts/python.exe --find-links <temporary-core-wheel-dir> <core-shared-wheel> <core-consumer-wheel> <core-provider-wheel> dist/consumer/<consumer-wheel> dist/provider/<provider-wheel>
.venv/Scripts/python.exe scripts/check.py
```

On Linux, use `.venv/bin/python` instead. Run `uv sync --locked` before installing the local test wheels; another sync can remove those wheels from the development environment. `scripts/check.py` uses the current interpreter and checks that the lock remains valid.

The installed-wheel test checks entry point discovery, versioned wire encoding, consumer result generation, disabled response behavior, malformed and forged results, authenticated-agent correlation, and an actual core Quart HTTP request/poll/result exchange. The last test reads `/api/clients/<id>` and confirms the received timeline event contains the requested sentence. Core unit and endpoint tests should also pass with neither null wheel installed; the extension test runs with both installed. The two modes verify that no in-core implementation shadows the extension.
