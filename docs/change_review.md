<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Change review

## Core and Python version requirements, 2026-12-19

The consumer and provider wheels now require `opamp-consumer>0.8.0` and `opamp-server>0.8.0`, respectively, and each requires Python `>=3.12`. This expresses the requested Python minor-version floor; `>3.11` would also allow later 3.11 patch releases. Core 0.9.0 remains the tested integration build, and both roles should use matching reviewed core wheels. The two packages remain independently installable and share only the versioned JSON payload contract.

Validation: the repository-local Python 3.12.13 check passed Ruff, Pylint, five installed-wheel tests with 92% branch coverage, and wheel/source-distribution verification. The built wheel metadata carries the new Python and core requirements, and `uv pip check` found no conflicts in the tested 0.9.0 integration environment. A future core release should be tested before deployment because the dependency range has no upper bound.

## Extraction and response, 2026-12-19

The null command is owned by two installed role distributions in this repository. Core retains generic registration, transport, UI queueing, and received-event display. The result contract is versioned JSON inside the existing CustomMessage envelope. The consumer creates the IP and UTC time locally. The provider checks the request UUID and authenticated agent before returning one event sentence. No shared library is needed for this small contract; core owns `opamp-shared` and each role depends on its matching core distribution.

Pending request correlation is process-local and bounded. A provider restart drops in-flight correlation, so a late result is ignored. Durable pending history would require a separate persistence design. The extension has no UI assets because the existing Commands UI and event timeline provide the complete interaction.

## Validation

- `uv sync --locked` prepared the repository-local environment. Matching 0.9.0 core role wheels were built from a reviewed local core checkout and installed only into that test environment alongside the two null role wheels; `uv pip check` found no dependency conflicts. Deployed packages depend on the named core distributions, not a checkout path.
- `scripts/check.py` passed Ruff, Pylint (10.00/10), five pytest cases with 92% branch coverage, wheel and source-distribution builds, and artifact checks for role separation, entry points, dependencies, and Apache licenses.
- The installed-wheel HTTP test advertised the capability, queued the null command through core's current UI-style pairs API, polled the request, ran the core consumer handler wrapper, returned the result through `AgentToServer`, and read the received sentence from core's client event API. The provider browser test displayed the received event in History.
- Core without the null wheels passed its targeted tests (160 cases) and the full repository check (1,564 Python tests). The repository check's issue and error logs were empty. Semgrep reported two existing `shell=True` locations in the unchanged CLI and config service source; neither is part of this extraction.
