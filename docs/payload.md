<!-- Copyright 2026 opamp.info; SPDX-License-Identifier: Apache-2.0 -->

# Version 1 payload

Both directions use the OpAMP `CustomMessage` protobuf field. `data` is UTF-8 JSON. No new protobuf field or separate result endpoint is needed.

## Request

```json
{"schema_version":1,"kind":"request","request_id":"c124b0a4-968d-40c6-8642-caa72a263aa3","action":"nullcommand","dummyValue":"example"}
```

The provider sets `capability=org.mp3monster.opamp_provider.nullcommand` and `type=Null Command`. `dummyValue` is optional text of at most 256 characters. The UI also sends `source` and `requested_at`; these are accepted as UI metadata and are not forwarded. Routing and raw wire fields are not user parameters.

## Result

The handler returns the following object to core. Core wraps it under `Command-result` alongside `Command-received` and `Command-executed-dtg` and sends it in `AgentToServer.custom_message` with the same capability and `type=result`.

```json
{"schema_version":1,"request_id":"c124b0a4-968d-40c6-8642-caa72a263aa3","agent_ip":"192.0.2.7","at":"2026-12-19T12:00:00+00:00","message":"agent 192.0.2.7 didnt do anything at 2026-12-19T12:00:00+00:00"}
```

The IP is selected from the consumer host's IPv4 addresses, preferring a non-loopback address. An isolated host falls back to `127.0.0.1`. The timestamp is UTC with an offset. The spelling `didnt` is part of the requested demonstration sentence. The provider validates the UUID, IP, timestamp, exact sentence, and authenticated agent association before it returns text for the UI event timeline. Unknown or repeated results produce no new event.
