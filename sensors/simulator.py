import json
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER_HOST = "localhost"
BROKER_PORT = 1883
MQTT_TOPIC = "factory/pump_01/telemetry"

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
        yield {
            "device_id": "Pump_01",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **reading,
        }


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="pump_01_simulator",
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

            print(f"Published: {payload}")
            time.sleep(1)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
