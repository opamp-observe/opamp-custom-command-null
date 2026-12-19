# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Consumer handler that proves request and response flow without side effects.

Core calls ``handle_message`` after capability dispatch, then calls
``execute_action`` and wraps its returned dictionary in a result CustomMessage.
The handler never sends transport messages directly.
"""

from __future__ import annotations

import ipaddress
import json
import logging
import socket
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from opamp_consumer.custom_handlers.handler_interface import CustomMessageHandlerInterface

if TYPE_CHECKING:
    from opamp_consumer.abstract_client import OpAMPClientData
    from opamp_consumer.opamp_client_interface import OpAMPClientInterface

CAPABILITY = "org.mp3monster.opamp_provider.nullcommand"
COMMAND_ID = "nullcommand"
SCHEMA_VERSION = 1
REQUEST_KIND = "request"
KEY_SCHEMA_VERSION = "schema_version"
KEY_KIND = "kind"
KEY_REQUEST_ID = "request_id"
KEY_ACTION = "action"
KEY_DUMMY_VALUE = "dummyValue"
KEY_AGENT_IP = "agent_ip"
KEY_AT = "at"
KEY_MESSAGE = "message"
LOOPBACK_IP = "127.0.0.1"
MAX_REQUEST_CHARACTERS = 65_536


def local_agent_ip() -> str:
    """Return a local IPv4 address, preferring a non-loopback interface.

    No remote service is contacted. Loopback is used when name resolution has
    no usable address, as on an isolated test host.
    """
    try:
        addresses = socket.getaddrinfo(socket.gethostname(), None, family=socket.AF_INET)
    except OSError:
        return LOOPBACK_IP
    for address in addresses:
        candidate = address[4][0]
        try:
            if not ipaddress.ip_address(candidate).is_loopback:
                return candidate
        except ValueError:
            continue
    return LOOPBACK_IP


class NullCommandHandler(CustomMessageHandlerInterface):
    """Return a JSON no-op result for one versioned null request."""

    supports_response = True

    def __init__(self) -> None:
        """Keep only the request fields needed for a result."""
        super().__init__()
        self._request_id: str | None = None
        self._dummy_value = ""
        self._client_data: OpAMPClientData | None = None

    def set_client_data(self, data: OpAMPClientData) -> None:
        """Accept core client data; this no-op handler needs no config fields."""
        self._client_data = data

    def get_fqdn(self) -> str:
        """Return the FQDN used for core handler discovery and dispatch."""
        return CAPABILITY

    def handle_message(self, message: str, message_type: str) -> None:
        """Reject malformed or unsupported requests before doing any work.

        Args:
            message: UTF-8 JSON request decoded by core.
            message_type: CustomMessage.type supplied by the provider.
        """
        self._request_id = None
        if len(message) > MAX_REQUEST_CHARACTERS:
            raise ValueError("null command request is too large")
        if message_type != "Null Command":
            raise ValueError("unsupported null command message type")
        payload = json.loads(message)
        if not isinstance(payload, dict):
            raise ValueError("null command request must be an object")
        version = payload.get(KEY_SCHEMA_VERSION)
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or version != SCHEMA_VERSION
            or payload.get(KEY_KIND) != REQUEST_KIND
        ):
            raise ValueError("unsupported null command request version or kind")
        if payload.get(KEY_ACTION) != COMMAND_ID:
            raise ValueError("invalid null command action")
        self._request_id = str(uuid.UUID(payload[KEY_REQUEST_ID]))
        dummy_value = payload.get(KEY_DUMMY_VALUE, "")
        if not isinstance(dummy_value, str):
            raise ValueError("dummyValue must be text")
        self._dummy_value = dummy_value

    def execute_action(self, action: str, opamp_client: OpAMPClientInterface) -> dict[str, Any]:
        """Return the requested sentence; core queues it when responses are enabled.

        Args:
            action: The action decoded by the base handler from request JSON.
            opamp_client: Active core client; core owns response permission/transport.
        """
        if action != COMMAND_ID or self._request_id is None:
            raise ValueError("null command request was not validated")
        logging.getLogger(__name__).debug("null command received dummyValue=%s", self._dummy_value)
        agent_ip = local_agent_ip()
        completed_at = datetime.now(UTC).isoformat(timespec="seconds")
        sentence = f"agent {agent_ip} didnt do anything at {completed_at}"
        return {
            KEY_SCHEMA_VERSION: SCHEMA_VERSION,
            KEY_REQUEST_ID: self._request_id,
            KEY_AGENT_IP: agent_ip,
            KEY_AT: completed_at,
            KEY_MESSAGE: sentence,
        }
