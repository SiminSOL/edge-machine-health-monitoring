from typing import Any


BASE_REQUIRED_FIELDS = {
    "device_id",
    "timestamp",
}

DEFAULT_SENSOR_FIELDS = {
    "temperature",
    "pressure",
    "flow",
}


def validate_payload(
    payload: Any,
    required_sensors=None,
) -> tuple[bool, str]:
    if not isinstance(payload, dict):
        return False, "Payload must be a JSON object"

    if required_sensors is None:
        sensor_fields = DEFAULT_SENSOR_FIELDS
    else:
        sensor_fields = set(required_sensors)

    required_fields = BASE_REQUIRED_FIELDS | sensor_fields
    missing_fields = required_fields - payload.keys()

    if missing_fields:
        return False, f"Missing fields: {sorted(missing_fields)}"

    if not isinstance(payload["device_id"], str):
        return False, "device_id must be a string"

    if not isinstance(payload["timestamp"], str):
        return False, "timestamp must be a string"

    for field in sensor_fields:
        value = payload[field]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, f"{field} must be numeric"

    return True, "valid"
