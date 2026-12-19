<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Provider package

The `opamp-null-provider` wheel installs `NullCommand` through the `opamp_provider.custom_commands` entry point. Install it only with `opamp-server==0.9.0`. Core owns the UI, API, queue, and transport. The extension owns request validation and the returned event summary.
