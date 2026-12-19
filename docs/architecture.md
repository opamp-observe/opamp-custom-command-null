<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Architecture

The provider wheel registers `nullcommand` in `opamp_provider.custom_commands`. The consumer wheel registers its handler in `opamp_consumer.custom_handlers`. No role imports the other role, and neither copies core modules. Core owns the installed entry point registries, capability checking, HTTP/WebSocket transport, result queue, and existing UI.

```mermaid
sequenceDiagram
    participant UI as Provider Commands UI
    participant P as Core provider
    participant PC as Null provider command
    participant C as Core consumer
    participant CH as Null consumer handler
    UI->>P: Queue nullcommand
    P->>PC: validate + build_message
    PC-->>P: ServerToAgent CustomMessage
    P-->>C: Deliver on poll or WebSocket
    C->>CH: Dispatch by capability
    CH-->>C: Version 1 JSON result
    C-->>P: AgentToServer CustomMessage
    P->>PC: handle_result(authenticated agent ID)
    PC-->>P: Validated sentence
    P-->>UI: Received event in client timeline
```

The capability is `org.mp3monster.opamp_provider.nullcommand`. The command ID stays `nullcommand`. Provider request IDs are UUIDs. The provider keeps a bounded, process-local pending map and displays only a valid response for the authenticated agent that received the request. Pending correlation is lost on provider restart; an in-flight result after restart is ignored. This example has no shared library: the two small role implementations define their matching payload keys independently and their installed-wheel integration test checks the contract. Core owns `opamp-shared` transitively through the role distributions.

The current provider UI submits key/value `pairs`; core resolves installed commands through the same validation path as identifier-based requests. The provider callback returns a bounded event summary, which core stores with `received` direction. Existing UI event rendering uses text content, so the sentence is displayed without treating it as HTML.
