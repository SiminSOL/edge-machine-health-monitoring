from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pytest

from edge.influx_manager import InfluxManager


@patch("edge.influx_manager.InfluxDBClient")
def test_save_telemetry_writes_point(mock_client_class):
    mock_client = Mock()
    mock_write_api = Mock()

    mock_client.write_api.return_value = mock_write_api
    mock_client_class.return_value = mock_client

    manager = InfluxManager(
        url="http://localhost:8086",
        token="test-token",
        org="test-org",
        bucket="test-bucket",
    )

    sample = {
        "device_id": "Pump_01",
        "temperature": 42.5,
        "pressure": 5.8,
        "flow": 31.2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    manager.save_telemetry(sample)

    mock_write_api.write.assert_called_once()

    write_arguments = mock_write_api.write.call_args.kwargs

    assert write_arguments["bucket"] == "test-bucket"
    assert write_arguments["org"] == "test-org"

    line_protocol = write_arguments["record"].to_line_protocol()

    assert "machine_telemetry,device_id=Pump_01" in line_protocol
    assert "temperature=42.5" in line_protocol
    assert "pressure=5.8" in line_protocol
    assert "flow=31.2" in line_protocol

    manager.close()
    mock_client.close.assert_called_once_with()


def test_missing_token_raises_value_error(monkeypatch):
    monkeypatch.delenv("INFLUXDB_TOKEN", raising=False)

    with pytest.raises(
        ValueError,
        match="INFLUXDB_TOKEN is not configured",
    ):
        InfluxManager(token="")
