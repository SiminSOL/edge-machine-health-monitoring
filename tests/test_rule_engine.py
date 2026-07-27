from edge.rule_engine import RuleEngine
import pytest

from edge.rule_engine import RuleEngine



def test_evaluate_normal_values():
    engine = RuleEngine()

    payload = {
        "device_id": "Pump_01",
        "temperature": 70,
        "pressure": 6,
        "flow": 30,
    }

    result = engine.evaluate(payload)

    assert result == {
        "temperature": "NORMAL",
        "pressure": "NORMAL",
        "flow": "NORMAL",
    }

def test_evaluate_warning_values():
    engine = RuleEngine()

    payload = {
        "device_id": "Pump_01",
        "temperature": 80,
        "pressure": 8,
        "flow": 30,
    }

    result = engine.evaluate(payload)

    assert result == {
        "temperature": "WARNING",
        "pressure": "WARNING",
        "flow": "NORMAL",
    }


def test_evaluate_alarm_at_thresholds():
    engine = RuleEngine()

    payload = {
        "device_id": "Pump_01",
        "temperature": 85,
        "pressure": 9,
        "flow": 20,
    }

    result = engine.evaluate(payload)

    assert result == {
        "temperature": "ALARM",
        "pressure": "ALARM",
        "flow": "ALARM",
    }


def test_unknown_device_raises_value_error():
    engine = RuleEngine()

    payload = {
        "device_id": "Unknown_Pump",
        "temperature": 70,
        "pressure": 6,
        "flow": 30,
    }

    with pytest.raises(
        ValueError,
        match="No rules configured for device: Unknown_Pump",
    ):
        engine.evaluate(payload)
