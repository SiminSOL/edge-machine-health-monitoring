from typing import Any


REQUIRED_FIELDS = {
    "device_id",
    "timestamp",
    "temperature",
    "pressure",
    "flow",
}

NUMERIC_FIELDS = {
    "temperature",
    "pressure",
    "flow",
}


def validate_payload(payload: Any) -> tuple[bool, str]:
    if not isinstance(payload, dict):
        return False, "Payload must be a JSON object"

    missing_fields = REQUIRED_FIELDS - payload.keys()

    if missing_fields:
        return False, f"Missing fields: {sorted(missing_fields)}"

    for field in NUMERIC_FIELDS:
        value = payload[field]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, f"{field} must be numeric"

    if not isinstance(payload["device_id"], str):
        return False, "device_id must be a string"

    if not isinstance(payload["timestamp"], str):
        return False, "timestamp must be a string"

    return True, "valid"
