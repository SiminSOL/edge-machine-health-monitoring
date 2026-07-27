import json
from unittest.mock import MagicMock, patch

import pytest

from edge.notification_manager import NotificationManager


EVENT = {
    "event_type": "ALARM_RAISED",
    "device_id": "Pump_01",
    "parameter": "temperature",
    "value": 90,
    "severity": "ALARM",
    "alarm_active": True,
    "timestamp": "2026-07-27T20:26:50+00:00",
}


def test_notification_is_skipped_when_webhook_is_disabled():
    manager = NotificationManager(webhook_url=None)

    with patch(
        "edge.notification_manager.urlopen"
    ) as urlopen_mock:
        result = manager.send_event(EVENT)

    assert result is False
    urlopen_mock.assert_not_called()


def test_notification_posts_event_to_webhook():
    response = MagicMock()
    response.__enter__.return_value.getcode.return_value = 204

    manager = NotificationManager(
        webhook_url="https://example.com/alarm-webhook",
        timeout_seconds=3,
    )

    with patch(
        "edge.notification_manager.urlopen",
        return_value=response,
    ) as urlopen_mock:
        result = manager.send_event(EVENT)

    assert result is True

    request = urlopen_mock.call_args.args[0]
    sent_payload = json.loads(request.data.decode("utf-8"))

    assert request.full_url == (
        "https://example.com/alarm-webhook"
    )
    assert request.get_method() == "POST"
    assert sent_payload["source"] == (
        "edge-machine-health-monitoring"
    )
    assert sent_payload["event_type"] == "ALARM_RAISED"
    assert sent_payload["device_id"] == "Pump_01"
    assert sent_payload["parameter"] == "temperature"
    assert urlopen_mock.call_args.kwargs["timeout"] == 3


def test_notification_raises_for_failed_http_response():
    response = MagicMock()
    response.__enter__.return_value.getcode.return_value = 500

    manager = NotificationManager(
        webhook_url="https://example.com/alarm-webhook"
    )

    with patch(
        "edge.notification_manager.urlopen",
        return_value=response,
    ):
        with pytest.raises(
            RuntimeError,
            match="HTTP 500",
        ):
            manager.send_event(EVENT)
