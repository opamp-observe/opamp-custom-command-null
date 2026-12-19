# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Provider registration, request creation, and correlated null-result display.

This is deliberately small enough to copy when creating another custom command.
The provider trusts core for agent authentication, but still correlates every
result with the agent and request that it originally queued.
"""

# The two independently installed role wheels repeat their small wire-key set.
# pylint: disable=duplicate-code

from __future__ import annotations

import ipaddress
import json
import threading
import uuid
from datetime import datetime, timedelta
from typing import Any

from opamp_provider.custom_commands import CustomCommandABC
from opamp_provider.proto import opamp_pb2

CAPABILITY = "org.mp3monster.opamp_provider.nullcommand"
COMMAND_ID = "nullcommand"
REQUEST_TYPE = "Null Command"
RESULT_TYPE = "result"
SCHEMA_VERSION = 1
REQUEST_KIND = "request"
MAX_DUMMY_LENGTH = 256
MAX_PENDING = 1024
MAX_RESULT_BYTES = 65_536
UTF8_ENCODING = "utf-8"
KEY_SCHEMA_VERSION = "schema_version"
KEY_KIND = "kind"
KEY_REQUEST_ID = "request_id"
KEY_ACTION = "action"
KEY_DUMMY_VALUE = "dummyValue"
KEY_AGENT_IP = "agent_ip"
KEY_AT = "at"
KEY_MESSAGE = "message"
KEY_COMMAND_RESULT = "Command-result"
UI_METADATA_KEYS = frozenset({"source", "requested_at"})
DISPLAY_NAME = "Null Command"
DESCRIPTION = "Checks custom command delivery without changing the agent"


class NullCommand(CustomCommandABC):
    """Build null requests and return validated, user-visible result text."""

    def __init__(self) -> None:
        """Keep bounded, process-local request ownership for result correlation."""
        self._pending: dict[str, str] = {}
        self._lock = threading.Lock()

    @property
    def command_id(self) -> str:
        """Return the stable identifier used by core's command registry."""
        return COMMAND_ID

    @property
    def capability(self) -> str:
        """Return the FQDN advertised by both provider and consumer."""
        return CAPABILITY

    @property
    def display_name(self) -> str:
        """Return the label shown in the existing Commands UI."""
        return DISPLAY_NAME

    @property
    def description(self) -> str:
        """Describe the safe demonstration action in metadata."""
        return DESCRIPTION

    @property
    def parameter_schema(self) -> list[dict[str, object]]:
        """Expose the optional value that travels through the request."""
        return [{
            "parametername": KEY_DUMMY_VALUE,
            "type": "string",
            "description": "Optional value logged by the consumer; no action is performed.",
            "isrequired": False,
        }]

    def validate(self, parameters: dict[str, Any]) -> str:
        """Accept only the optional demo value and core UI metadata.

        Args:
            parameters: Values submitted to the core API or Commands UI.
        """
        if set(parameters) - ({KEY_DUMMY_VALUE} | UI_METADATA_KEYS):
            raise ValueError("unsupported null command parameter")
        dummy_value = parameters.get(KEY_DUMMY_VALUE, "")
        if not isinstance(dummy_value, str) or len(dummy_value) > MAX_DUMMY_LENGTH:
            raise ValueError("dummyValue must be text of at most 256 characters")
        return dummy_value

    def build_message(self, agent_id: str, request: str) -> opamp_pb2.CustomMessage:
        """Create a request UUID and remember the authenticated destination agent."""
        request_id = str(uuid.uuid4())
        with self._lock:
            if len(self._pending) >= MAX_PENDING:
                self._pending.pop(next(iter(self._pending)))
            self._pending[request_id] = agent_id
        payload = {
            KEY_SCHEMA_VERSION: SCHEMA_VERSION,
            KEY_KIND: REQUEST_KIND,
            KEY_REQUEST_ID: request_id,
            KEY_ACTION: COMMAND_ID,
            KEY_DUMMY_VALUE: request,
        }
        return opamp_pb2.CustomMessage(
            capability=CAPABILITY,
            type=REQUEST_TYPE,
            data=json.dumps(payload, sort_keys=True).encode(UTF8_ENCODING),
        )

    def handle_result(self, agent_id: str, message: opamp_pb2.CustomMessage) -> str | None:
        """Validate the result and return its sentence for core's UI timeline.

        Args:
            agent_id: Authenticated identity supplied by core's transport.
            message: AgentToServer custom result routed by core's registry.
        """
        if (
            message.capability != CAPABILITY
            or message.type != RESULT_TYPE
            or len(message.data) > MAX_RESULT_BYTES
        ):
            return None
        try:
            envelope = json.loads(message.data)
            result = envelope[KEY_COMMAND_RESULT]
            request_id = str(uuid.UUID(result[KEY_REQUEST_ID]))
            parsed_ip = ipaddress.ip_address(result[KEY_AGENT_IP])
            if not isinstance(parsed_ip, ipaddress.IPv4Address):
                raise ValueError("null result requires an IPv4 address")
            agent_ip = str(parsed_ip)
            completed_at = datetime.fromisoformat(result[KEY_AT])
            if completed_at.tzinfo is None or completed_at.utcoffset() != timedelta(0):
                return None
            expected = f"agent {agent_ip} didnt do anything at {result[KEY_AT]}"
            version = result[KEY_SCHEMA_VERSION]
            if (
                not isinstance(version, int)
                or isinstance(version, bool)
                or version != SCHEMA_VERSION
                or result[KEY_MESSAGE] != expected
            ):
                return None
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return None
        with self._lock:
            if self._pending.get(request_id) != agent_id:
                return None
            del self._pending[request_id]
        return expected


def create_command() -> NullCommand:
    """Entry-point factory called once by core's installed-command registry."""
    return NullCommand()
