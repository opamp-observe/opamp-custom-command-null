<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# OpAMP null command extension

This independently installable example moves the `nullcommand` custom command out of OpAMP core. It demonstrates registration, capability advertisement, request validation, consumer execution, AgentToServer result delivery, and display in the provider's existing client event timeline. The consumer changes no agent state. Its result sentence is `agent <ip> didnt do anything at <date-time>`, using the consumer's local IPv4 address and UTC completion time.

Install `opamp-null-provider` beside `opamp-server==0.9.0`, and `opamp-null-consumer` beside `opamp-consumer==0.9.0`. Each role wheel is independent. Core owns `opamp-shared`, transports, UI, and the generic command registry. This repository owns the null request/result contract and both role implementations.

Start with the [architecture](docs/architecture.md), [versioned payload](docs/payload.md), [deployment](docs/deployment.md), and [testing](docs/testing.md) guides. [Use this as a template](docs/template.md) explains every extension seam and the tests to copy.
