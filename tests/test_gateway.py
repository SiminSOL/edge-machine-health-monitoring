import importlib
import sys
from unittest.mock import MagicMock

import pytest

import edge.database_manager
import edge.influx_manager


def import_gateway_without_external_services(monkeypatch):
    monkeypatch.setattr(
        edge.database_manager,
        "DatabaseManager",
        MagicMock,
    )
    monkeypatch.setattr(
        edge.influx_manager,
        "InfluxManager",
        MagicMock,
    )

    sys.modules.pop("gateway", None)

    return importlib.import_module("gateway")


def test_mqtt_connect_succeeds_after_temporary_failures(
    monkeypatch,
):
    gateway = import_gateway_without_external_services(
        monkeypatch
    )
    client = MagicMock()

    client.connect.side_effect = [
        OSError("Broker temporarily unavailable"),
        OSError("Broker temporarily unavailable"),
        gateway.mqtt.MQTT_ERR_SUCCESS,
    ]

    delays = []

    monkeypatch.setattr(
        gateway,
        "MQTT_CONNECT_MAX_RETRIES",
        3,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_DELAY_SECONDS",
        0.1,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_MAX_DELAY_SECONDS",
        1.0,
    )
    monkeypatch.setattr(
        gateway.time,
        "sleep",
        delays.append,
    )

    gateway.connect_with_retry(client)

    assert client.connect.call_count == 3
    assert delays == [0.1, 0.2]


def test_mqtt_connect_raises_after_maximum_attempts(
    monkeypatch,
):
    gateway = import_gateway_without_external_services(
        monkeypatch
    )
    client = MagicMock()

    client.connect.side_effect = OSError(
        "Broker unavailable"
    )

    delays = []

    monkeypatch.setattr(
        gateway,
        "MQTT_CONNECT_MAX_RETRIES",
        3,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_DELAY_SECONDS",
        0.1,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_MAX_DELAY_SECONDS",
        1.0,
    )
    monkeypatch.setattr(
        gateway.time,
        "sleep",
        delays.append,
    )

    with pytest.raises(
        OSError,
        match="Broker unavailable",
    ):
        gateway.connect_with_retry(client)

    assert client.connect.call_count == 3
    assert delays == [0.1, 0.2]


def test_mqtt_retry_delay_respects_maximum(
    monkeypatch,
):
    gateway = import_gateway_without_external_services(
        monkeypatch
    )
    client = MagicMock()

    client.connect.side_effect = [
        OSError("First failure"),
        OSError("Second failure"),
        OSError("Third failure"),
        gateway.mqtt.MQTT_ERR_SUCCESS,
    ]

    delays = []

    monkeypatch.setattr(
        gateway,
        "MQTT_CONNECT_MAX_RETRIES",
        4,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_DELAY_SECONDS",
        2.0,
    )
    monkeypatch.setattr(
        gateway,
        "MQTT_RETRY_MAX_DELAY_SECONDS",
        3.0,
    )
    monkeypatch.setattr(
        gateway.time,
        "sleep",
        delays.append,
    )

    gateway.connect_with_retry(client)

    assert client.connect.call_count == 4
    assert delays == [2.0, 3.0, 3.0]
