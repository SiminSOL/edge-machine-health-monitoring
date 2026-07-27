import json
from typing import Any
from urllib.request import Request, urlopen


class NotificationManager:
    def __init__(
        self,
        webhook_url: str | None,
        timeout_seconds: float = 5.0,
    ) -> None:
        self.webhook_url = webhook_url
        self.timeout_seconds = timeout_seconds

    @property
    def enabled(self) -> bool:
        return bool(self.webhook_url)

    def send_event(self, event: dict[str, Any]) -> bool:
        if not self.enabled:
            return False

        payload = {
            "source": "edge-machine-health-monitoring",
            "event_type": event["event_type"],
            "device_id": event["device_id"],
            "parameter": event["parameter"],
            "value": event["value"],
            "severity": event["severity"],
            "alarm_active": event["alarm_active"],
            "timestamp": event["timestamp"],
        }

        request = Request(
            url=self.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(
            request,
            timeout=self.timeout_seconds,
        ) as response:
            status_code = response.getcode()

        if not 200 <= status_code < 300:
            raise RuntimeError(
                f"Notification webhook returned HTTP {status_code}"
            )

        return True
