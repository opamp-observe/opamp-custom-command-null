# Copyright 2026 opamp.info
# SPDX-License-Identifier: Apache-2.0
"""Contract and end-to-end tests against installed OpAMP core role wheels."""

from __future__ import annotations

import ipaddress
import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from opamp_consumer.custom_handlers import registry
from opamp_consumer.proto import opamp_pb2 as consumer_pb2
from opamp_provider.app import STORE, app
from opamp_provider.custom_commands import (
    dispatch_result,
    installed_commands,
    prepare_command,
    queued_message,
)
from opamp_provider.proto import opamp_pb2 as provider_pb2

from opamp_null_consumer import handler as consumer_handler
from opamp_null_provider.command import CAPABILITY, COMMAND_ID, NullCommand


def responding_client(allowed: bool = True) -> SimpleNamespace:
    """Model the core response permission decision at the handler boundary."""
    return SimpleNamespace(can_send_custom_response=lambda _capability: allowed)


def execute_wire_request(request: provider_pb2.CustomMessage, allowed: bool = True):
    """Dispatch the provider's serialized message through the consumer handler."""
    handlers = registry.build_factory_lookup(Path(registry.__file__).parent, allow_custom_capabilities=True)
    handler = handlers[CAPABILITY]()
    handler.set_custom_message_handler(consumer_pb2.CustomMessage(
        capability=request.capability, type=request.type, data=request.data,
    ))
    return handler.execute(responding_client(allowed))


def test_installed_entry_points_and_result_contract(monkeypatch) -> None:
    """Installed roles agree on capability and expose a correlated JSON sentence."""
    monkeypatch.setattr(consumer_handler, "local_agent_ip", lambda: "192.0.2.7")
    assert isinstance(installed_commands()[COMMAND_ID], NullCommand)
    operation, values = prepare_command(COMMAND_ID, "agent-1", {"dummyValue": "example"})
    assert operation == COMMAND_ID
    request = queued_message(values)
    request_data = json.loads(request.data)
    assert request_data["dummyValue"] == "example"
    response = execute_wire_request(request)
    assert response is not None
    assert response.capability == CAPABILITY
    result = json.loads(response.data)["Command-result"]
    assert result["request_id"] == request_data["request_id"]
    assert ipaddress.ip_address(result["agent_ip"]) == ipaddress.ip_address("192.0.2.7")
    assert datetime.fromisoformat(result["at"]).tzinfo is not None
    expected = f"agent 192.0.2.7 didnt do anything at {result['at']}"
    assert result["message"] == expected
    summary = dispatch_result("agent-1", provider_pb2.CustomMessage(
        capability=response.capability, type=response.type, data=response.data,
    ))
    assert summary == expected
    assert dispatch_result("agent-1", provider_pb2.CustomMessage(
        capability=response.capability, type=response.type, data=response.data,
    )) is None


def test_validation_gating_and_agent_correlation(monkeypatch) -> None:
    """Bad input, disabled replies, and another agent cannot produce a UI event."""
    command = installed_commands()[COMMAND_ID]
    for parameters in ({"capability": CAPABILITY}, {"dummyValue": []}, {"dummyValue": "x" * 257}):
        with pytest.raises(ValueError):
            command.validate(parameters)
    monkeypatch.setattr(consumer_handler, "local_agent_ip", lambda: "127.0.0.1")
    _, values = prepare_command(COMMAND_ID, "agent-2", {})
    request = queued_message(values)
    assert execute_wire_request(request, allowed=False) is None
    response = execute_wire_request(request)
    result_message = provider_pb2.CustomMessage(
        capability=response.capability, type=response.type, data=response.data,
    )
    assert dispatch_result("different-agent", result_message) is None
    tampered = json.loads(response.data)
    tampered["Command-result"]["message"] = "forged"
    assert dispatch_result("agent-2", provider_pb2.CustomMessage(
        capability=CAPABILITY, type="result", data=json.dumps(tampered).encode(),
    )) is None
    assert dispatch_result("agent-2", result_message).startswith("agent 127.0.0.1")


def test_consumer_rejects_bad_requests_and_resolves_local_ip(monkeypatch) -> None:
    """Malformed versions and IDs fail before execution; isolated hosts use loopback."""
    handler = consumer_handler.NullCommandHandler()
    with pytest.raises(ValueError, match="message type"):
        handler.handle_message("{}", "unexpected")
    with pytest.raises(ValueError, match="version or kind"):
        handler.handle_message('{"schema_version":2,"kind":"request"}', "Null Command")
    with pytest.raises(ValueError, match="version or kind"):
        handler.handle_message('{"schema_version":true,"kind":"request"}', "Null Command")
    with pytest.raises(ValueError, match="action"):
        handler.handle_message(
            '{"schema_version":1,"kind":"request","action":"other"}', "Null Command"
        )
    with pytest.raises(ValueError):
        handler.handle_message(
            '{"schema_version":1,"kind":"request","action":"nullcommand","request_id":"bad"}',
            "Null Command",
        )
    with pytest.raises(ValueError, match="dummyValue"):
        handler.handle_message(
            '{"schema_version":1,"kind":"request","action":"nullcommand",'
            '"request_id":"c124b0a4-968d-40c6-8642-caa72a263aa3","dummyValue":[]}',
            "Null Command",
        )
    monkeypatch.setattr(consumer_handler.socket, "getaddrinfo", lambda *_args, **_kwargs: [
        (None, None, None, None, ("127.0.0.1", 0)),
        (None, None, None, None, ("192.0.2.9", 0)),
    ])
    assert consumer_handler.local_agent_ip() == "192.0.2.9"
    monkeypatch.setattr(consumer_handler.socket, "getaddrinfo", lambda *_args, **_kwargs: [
        (None, None, None, None, ("127.0.0.1", 0)),
    ])
    assert consumer_handler.local_agent_ip() == "127.0.0.1"


def test_provider_ignores_malformed_and_oversized_results() -> None:
    """Untrusted AgentToServer data never becomes timeline text without validation."""
    command = NullCommand()
    request = command.build_message("agent-3", "")
    request_id = json.loads(request.data)["request_id"]
    valid = {
        "schema_version": 1,
        "request_id": request_id,
        "agent_ip": "203.0.113.4",
        "at": "2026-12-19T12:00:00+00:00",
        "message": "agent 203.0.113.4 didnt do anything at 2026-12-19T12:00:00+00:00",
    }
    for result in (
        {**valid, "agent_ip": "invalid"},
        {**valid, "agent_ip": "::1"},
        {**valid, "at": "not-a-date"},
        {**valid, "at": "2026-12-19T12:00:00+01:00"},
        {**valid, "schema_version": 2},
        {**valid, "schema_version": True},
    ):
        message = provider_pb2.CustomMessage(
            capability=CAPABILITY,
            type="result",
            data=json.dumps({"Command-result": result}).encode(),
        )
        assert command.handle_result("agent-3", message) is None
    too_large = provider_pb2.CustomMessage(
        capability=CAPABILITY, type="result", data=b"x" * 65_537,
    )
    assert command.handle_result("agent-3", too_large) is None
    accepted = provider_pb2.CustomMessage(
        capability=CAPABILITY, type="result", data=json.dumps({"Command-result": valid}).encode(),
    )
    assert command.handle_result("agent-3", accepted) == valid["message"]


@pytest.mark.asyncio
async def test_core_http_round_trip_displays_result_in_existing_ui_timeline(monkeypatch) -> None:
    """Queue through core API, poll OpAMP, reply, then read the UI's event model."""
    monkeypatch.setattr(consumer_handler, "local_agent_ip", lambda: "198.51.100.8")
    STORE._clients.clear()
    client_uid = bytes.fromhex("000000000000000000000000000000ad")
    client_id = client_uid.hex()
    async with app.test_client() as client:
        advertisement = provider_pb2.AgentToServer(instance_uid=client_uid, sequence_num=1)
        advertisement.custom_capabilities.capabilities.append(CAPABILITY)
        assert (await client.post("/v1/opamp", data=advertisement.SerializeToString())).status_code == 200
        queued = await client.post(
            f"/api/clients/{client_id}/commands",
            json={"pairs": [
                {"key": "classifier", "value": "custom"},
                {"key": "operation", "value": COMMAND_ID},
                {"key": "capability", "value": CAPABILITY},
                {"key": "dummyValue", "value": "ui-check"},
                {"key": "source", "value": "ui"},
                {"key": "requested_at", "value": "2026-12-19T12:00:00Z"},
            ]},
        )
        assert queued.status_code == 201
        poll = provider_pb2.AgentToServer(instance_uid=client_uid, sequence_num=2)
        reply = await client.post("/v1/opamp", data=poll.SerializeToString())
        request = provider_pb2.ServerToAgent()
        request.ParseFromString(await reply.get_data())
        assert request.custom_message.capability == CAPABILITY
        result = execute_wire_request(request.custom_message)
        agent_reply = provider_pb2.AgentToServer(instance_uid=client_uid, sequence_num=3)
        agent_reply.custom_message.CopyFrom(provider_pb2.CustomMessage(
            capability=result.capability, type=result.type, data=result.data,
        ))
        assert (await client.post("/v1/opamp", data=agent_reply.SerializeToString())).status_code == 200
        client_response = await client.get(f"/api/clients/{client_id}")
        payload = await client_response.get_json()
    events = payload["events"]
    summaries = [item["event_description"] for item in events if item.get("event_direction") == "received"]
    assert any(text.startswith("agent 198.51.100.8 didnt do anything at ") for text in summaries)
