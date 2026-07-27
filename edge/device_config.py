from pathlib import Path

import yaml


DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "config"
    / "devices.yaml"
)


def load_devices(config_path=DEFAULT_CONFIG_PATH):
    config_path = Path(config_path)

    with config_path.open("r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file) or {}

    devices = config.get("devices")

    if not isinstance(devices, list) or not devices:
        raise ValueError(
            "devices.yaml must contain a non-empty 'devices' list"
        )

    configured_devices = {}

    for device in devices:
        if not isinstance(device, dict):
            raise ValueError("Each device configuration must be a mapping")

        device_id = device.get("device_id")
        mqtt_topic = device.get("mqtt_topic")
        sensors = device.get("sensors")

        if not isinstance(device_id, str) or not device_id:
            raise ValueError("Each device must have a valid device_id")

        if not isinstance(mqtt_topic, str) or not mqtt_topic:
            raise ValueError(
                f"Device {device_id} must have a valid mqtt_topic"
            )

        if (
            not isinstance(sensors, list)
            or not sensors
            or not all(isinstance(sensor, str) for sensor in sensors)
        ):
            raise ValueError(
                f"Device {device_id} must have a valid sensors list"
            )

        if device_id in configured_devices:
            raise ValueError(f"Duplicate device_id: {device_id}")

        configured_devices[device_id] = {
            "device_id": device_id,
            "mqtt_topic": mqtt_topic,
            "sensors": sensors,
        }

    return configured_devices
