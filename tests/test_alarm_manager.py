from edge.alarm_manager import AlarmManager
from edge.rule_engine import RuleEngine


def create_alarm_manager() -> AlarmManager:
    engine = RuleEngine()
    return AlarmManager(engine.rules)


def activate_temperature_alarm(
    manager: AlarmManager,
) -> dict:
    manager.process("Pump_01", "temperature", 85, "ALARM")
    manager.process("Pump_01", "temperature", 86, "ALARM")

    return manager.process(
        "Pump_01",
        "temperature",
        87,
        "ALARM",
    )


def test_alarm_activates_after_three_consecutive_samples():
    manager = create_alarm_manager()

    first = manager.process(
        "Pump_01",
        "temperature",
        85,
        "ALARM",
    )
    second = manager.process(
        "Pump_01",
        "temperature",
        86,
        "ALARM",
    )
    third = manager.process(
        "Pump_01",
        "temperature",
        87,
        "ALARM",
    )

    assert first["alarm_active"] is False
    assert second["alarm_active"] is False
    assert third["alarm_active"] is True
    assert third["event"] == "ALARM_RAISED"


def test_non_alarm_sample_resets_consecutive_counter():
    manager = create_alarm_manager()

    manager.process("Pump_01", "temperature", 85, "ALARM")
    manager.process("Pump_01", "temperature", 86, "ALARM")

    result = manager.process(
        "Pump_01",
        "temperature",
        80,
        "WARNING",
    )

    assert result["consecutive_count"] == 0
    assert result["alarm_active"] is False
    assert result["event"] is None


def test_active_alarm_remains_inside_hysteresis_zone():
    manager = create_alarm_manager()
    activate_temperature_alarm(manager)

    result = manager.process(
        "Pump_01",
        "temperature",
        83,
        "WARNING",
    )

    assert result["previous_active"] is True
    assert result["alarm_active"] is True
    assert result["event"] is None


def test_temperature_alarm_clears_below_clear_threshold():
    manager = create_alarm_manager()
    activate_temperature_alarm(manager)

    result = manager.process(
        "Pump_01",
        "temperature",
        79,
        "WARNING",
    )

    assert result["previous_active"] is True
    assert result["alarm_active"] is False
    assert result["event"] == "ALARM_CLEARED"


def test_flow_alarm_uses_clear_above_threshold():
    manager = create_alarm_manager()

    manager.process("Pump_01", "flow", 20, "ALARM")
    manager.process("Pump_01", "flow", 19, "ALARM")
    raised = manager.process(
        "Pump_01",
        "flow",
        18,
        "ALARM",
    )

    still_active = manager.process(
        "Pump_01",
        "flow",
        22,
        "NORMAL",
    )
    cleared = manager.process(
        "Pump_01",
        "flow",
        26,
        "NORMAL",
    )

    assert raised["event"] == "ALARM_RAISED"
    assert still_active["alarm_active"] is True
    assert still_active["event"] is None
    assert cleared["alarm_active"] is False
    assert cleared["event"] == "ALARM_CLEARED"
