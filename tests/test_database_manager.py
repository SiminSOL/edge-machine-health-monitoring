from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pymongo.errors import PyMongoError

from edge.database_manager import DatabaseManager


def create_database_manager(
    max_retries: int = 3,
    retry_delay_seconds: float = 0.1,
) -> DatabaseManager:
    manager = DatabaseManager.__new__(DatabaseManager)
    manager.max_retries = max_retries
    manager.retry_delay_seconds = retry_delay_seconds

    return manager


def test_retry_succeeds_after_temporary_failures(monkeypatch):
    manager = create_database_manager()
    attempts = 0
    delays = []

    def temporary_failure():
        nonlocal attempts
        attempts += 1

        if attempts < 3:
            raise PyMongoError("MongoDB temporarily unavailable")

        return "success"

    monkeypatch.setattr(
        "edge.database_manager.time.sleep",
        delays.append,
    )

    result = manager._run_with_retry(
        operation=temporary_failure,
        operation_name="Test operation",
    )

    assert result == "success"
    assert attempts == 3
    assert delays == [0.1, 0.2]


def test_retry_raises_after_maximum_attempts(monkeypatch):
    manager = create_database_manager()
    attempts = 0
    delays = []

    def permanent_failure():
        nonlocal attempts
        attempts += 1
        raise PyMongoError("MongoDB unavailable")

    monkeypatch.setattr(
        "edge.database_manager.time.sleep",
        delays.append,
    )

    with pytest.raises(
        PyMongoError,
        match="MongoDB unavailable",
    ):
        manager._run_with_retry(
            operation=permanent_failure,
            operation_name="Test operation",
        )

    assert attempts == 3
    assert delays == [0.1, 0.2]


def test_save_event_retries_after_temporary_failure(monkeypatch):
    manager = create_database_manager()
    manager.collection = MagicMock()

    manager.collection.insert_one.side_effect = [
        PyMongoError("Temporary insert failure"),
        SimpleNamespace(inserted_id="event-123"),
    ]

    delays = []

    monkeypatch.setattr(
        "edge.database_manager.time.sleep",
        delays.append,
    )

    event = {
        "device_id": "Pump_01",
        "parameter": "temperature",
        "event_type": "ALARM_RAISED",
    }

    inserted_id = manager.save_event(event)

    assert inserted_id == "event-123"
    assert manager.collection.insert_one.call_count == 2
    assert delays == [0.1]
