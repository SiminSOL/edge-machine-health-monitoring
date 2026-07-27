from datetime import datetime, timezone
from typing import Any


class EventManager:
    def create_alarm_event(
        self,
        device_id: str,
        parameter: str,
        value: float,
        alarm_result: dict[str, Any],
    ) -> dict[str, Any] | None:
        previous_active = alarm_result["previous_active"]
        current_active = alarm_result["alarm_active"]

        # Create an event only when the alarm state changes.
        if previous_active == current_active:
            return None

        if current_active:
            event_type = "ALARM_RAISED"
            severity = "ALARM"
        else:
            event_type = "ALARM_CLEARED"
            severity = "NORMAL"

        return {
            "event_type": event_type,
            "device_id": device_id,
            "parameter": parameter,
            "value": value,
            "severity": severity,
            "alarm_active": current_active,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
