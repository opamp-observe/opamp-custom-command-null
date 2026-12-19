<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Build and deploy

Use Python 3.12 or newer and `uv`. The two role distributions require matching OpAMP core role packages newer than 0.8.0; integration is tested with 0.9.0. The root `uv.lock` is for development tools; it does not install core or the extension into a service. The build helper stages the one repository `LICENSE` in each temporary role build root and produces wheels and source distributions under `dist/`.

```powershell
uv sync --locked
uv run --locked python scripts/build_packages.py
```

Install `dist/provider/opamp_null_provider-0.1.0-py3-none-any.whl` in the provider service environment, and `dist/consumer/opamp_null_consumer-0.1.0-py3-none-any.whl` in the consumer service environment. Install matching core 0.9.0 wheels from a reviewed `opamp-observe/opamp-core` release or commit first if unavailable from an index. Do not use sibling checkout paths or editable core packages in deployed service environments. Restart both services so entry points are discovered.

In the **full OpAMP configuration**, enable `consumer.allow_custom_capabilities` and `consumer.allow_custom_responses`; see the clearly labeled [consumer-only fragment](../config/consumer-only/null-command.fragment.json). The first setting advertises the capability. The second lets core queue the JSON result on the next HTTP poll or WebSocket exchange. The provider needs no null-specific configuration. Core's normal API authorization applies to command submission and event viewing.

The consumer and provider must have separate role installs; each role wheel depends only on its matching core role. No browser runtime dependency is added to the server. The provider registration and the consumer's advertised capability must match before queueing. The current `0.9.0` core source is under active development; use the same reviewed build for both roles.
