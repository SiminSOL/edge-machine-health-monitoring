from collections import defaultdict
from typing import Any


class AlarmManager:
    def __init__(self, rules: dict[str, Any]) -> None:
        self.rules = rules
        self.counters = defaultdict(int)
        self.active_alarms = defaultdict(bool)

    def process(
        self,
        device_id: str,
        parameter: str,
        value: float,
        state: str,
    ) -> dict[str, Any]:
        if device_id not in self.rules:
            raise ValueError(f"No rules configured for device: {device_id}")

        if parameter not in self.rules[device_id]:
            raise ValueError(
                f"No rules configured for parameter: {parameter}"
            )

        key = (device_id, parameter)
        parameter_rules = self.rules[device_id][parameter]

        previous_active = self.active_alarms[key]
        event = None

        consecutive_samples = parameter_rules.get(
            "consecutive_samples",
            1,
        )

        if previous_active:
            if self._should_clear(value, parameter_rules):
                self.active_alarms[key] = False
                self.counters[key] = 0
                event = "ALARM_CLEARED"
            else:
                # Keep the alarm active inside the hysteresis zone.
                self.active_alarms[key] = True
                self.counters[key] = consecutive_samples

        elif state == "ALARM":
            self.counters[key] += 1

            if self.counters[key] >= consecutive_samples:
                self.counters[key] = consecutive_samples
                self.active_alarms[key] = True
                event = "ALARM_RAISED"

        else:
            # A non-alarm sample interrupts consecutive detection.
            self.counters[key] = 0

        return {
            "device_id": device_id,
            "parameter": parameter,
            "value": value,
            "input_state": state,
            "consecutive_count": self.counters[key],
            "previous_active": previous_active,
            "alarm_active": self.active_alarms[key],
            "event": event,
        }

    @staticmethod
    def _should_clear(
        value: float,
        parameter_rules: dict[str, Any],
    ) -> bool:
        if "clear_below" in parameter_rules:
            return value < parameter_rules["clear_below"]

        if "clear_above" in parameter_rules:
            return value > parameter_rules["clear_above"]

        raise ValueError("No alarm clear threshold configured")
