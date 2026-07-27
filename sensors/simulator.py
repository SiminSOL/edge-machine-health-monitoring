import json
import os
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from edge.device_config import load_devices


load_dotenv()

BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
DEVICE_ID = os.getenv("DEVICE_ID", "Pump_01")

DEVICES = load_devices()

if DEVICE_ID not in DEVICES:
    raise ValueError(
        f"Unknown DEVICE_ID '{DEVICE_ID}'. "
        f"Configured devices: {', '.join(DEVICES)}"
    )

DEVICE = DEVICES[DEVICE_ID]
MQTT_TOPIC = DEVICE["mqtt_topic"]
SENSORS = DEVICE["sensors"]


SCENARIO = [
    {"temperature": 60, "pressure": 5.0, "flow": 35},
    {"temperature": 65, "pressure": 5.5, "flow": 34},
    {"temperature": 72, "pressure": 6.5, "flow": 32},
    {"temperature": 76, "pressure": 7.2, "flow": 30},
    {"temperature": 78, "pressure": 7.5, "flow": 28},
    {"temperature": 80, "pressure": 7.8, "flow": 27},
    {"temperature": 86, "pressure": 9.1, "flow": 18},
    {"temperature": 88, "pressure": 9.4, "flow": 17},
    {"temperature": 90, "pressure": 9.8, "flow": 15},
    {"temperature": 79, "pressure": 7.9, "flow": 26},
    {"temperature": 77, "pressure": 7.7, "flow": 27},
    {"temperature": 74, "pressure": 7.2, "flow": 29},
]


def generate_readings():
    for reading in SCENARIO:
        missing_sensors = [
            sensor for sensor in SENSORS
            if sensor not in reading
        ]

        if missing_sensors:
            raise ValueError(
                f"Scenario is missing configured sensors: {missing_sensors}"
            )

        yield {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **{
                sensor: reading[sensor]
                for sensor in SENSORS
            },
        }


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"{DEVICE_ID.lower()}_simulator",
    )

    if bool(MQTT_USERNAME) != bool(MQTT_PASSWORD):
        raise ValueError(
            "MQTT_USERNAME and MQTT_PASSWORD must either both be set "
            "or both be omitted."
        )

    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(
            username=MQTT_USERNAME,
            password=MQTT_PASSWORD,
        )

    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()

    try:
        for sample in generate_readings():
            payload = json.dumps(sample)

            result = client.publish(
                MQTT_TOPIC,
                payload,
                qos=1,
            )

            result.wait_for_publish()

            print(f"Published to {MQTT_TOPIC}: {payload}")
            time.sleep(1)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
