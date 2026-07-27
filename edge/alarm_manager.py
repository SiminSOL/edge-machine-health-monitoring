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
        state: str,
    ) -> dict[str, Any]:
        key = (device_id, parameter)

        previous_active = self.active_alarms[key]

        consecutive_samples = self.rules[device_id][parameter].get(
            "consecutive_samples",
            1,
        )

        if state == "ALARM":
            self.counters[key] += 1

            if self.counters[key] >= consecutive_samples:
                self.active_alarms[key] = True
        else:
            self.counters[key] = 0
            self.active_alarms[key] = False

        return {
            "device_id": device_id,
            "parameter": parameter,
            "input_state": state,
            "consecutive_count": self.counters[key],
            "previous_active": previous_active,
            "alarm_active": self.active_alarms[key],
        }
