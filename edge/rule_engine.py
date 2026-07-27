from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RULES_FILE = PROJECT_ROOT / "config" / "rules.yaml"


class RuleEngine:
    def __init__(self, rules_file: Path = RULES_FILE) -> None:
        self.rules = self._load_rules(rules_file)

    @staticmethod
    def _load_rules(rules_file: Path) -> dict[str, Any]:
        with rules_file.open("r", encoding="utf-8") as file:
            rules = yaml.safe_load(file)

        if not isinstance(rules, dict):
            raise ValueError("Rules configuration must contain a dictionary")

        return rules

    def evaluate(self, payload: dict[str, Any]) -> dict[str, str]:
        device_id = payload["device_id"]

        if device_id not in self.rules:
            raise ValueError(f"No rules configured for device: {device_id}")

        device_rules = self.rules[device_id]

        return {
            "temperature": self._evaluate_high_limit(
                value=payload["temperature"],
                rules=device_rules["temperature"],
            ),
            "pressure": self._evaluate_high_limit(
                value=payload["pressure"],
                rules=device_rules["pressure"],
            ),
            "flow": self._evaluate_low_limit(
                value=payload["flow"],
                rules=device_rules["flow"],
            ),
        }

    @staticmethod
    def _evaluate_high_limit(value: float, rules: dict[str, Any]) -> str:
        if value >= rules["alarm"]:
            return "ALARM"

        if value >= rules["warning"]:
            return "WARNING"

        return "NORMAL"

    @staticmethod
    def _evaluate_low_limit(value: float, rules: dict[str, Any]) -> str:
        if value <= rules["low_alarm"]:
            return "ALARM"

        return "NORMAL"
