import json
import logging

import paho.mqtt.client as mqtt

from edge.alarm_manager import AlarmManager
from edge.database_manager import DatabaseManager
from edge.event_manager import EventManager
from edge.influx_manager import InfluxManager
from edge.rule_engine import RuleEngine
from edge.validator import validate_payload


BROKER_HOST = "localhost"
BROKER_PORT = 1883
MQTT_TOPIC = "factory/+/telemetry"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("edge-gateway")


rule_engine = RuleEngine()
alarm_manager = AlarmManager(rule_engine.rules)
event_manager = EventManager()
database_manager = DatabaseManager()
influx_manager = InfluxManager()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        logger.info("Connected to MQTT broker")

        client.subscribe(
            MQTT_TOPIC,
            qos=1,
        )

        logger.info(
            "Subscribed to %s",
            MQTT_TOPIC,
        )
    else:
        logger.error(
            "MQTT connection failed: %s",
            reason_code,
        )


def on_message(client, userdata, message):
    try:
        payload_text = message.payload.decode("utf-8")
        payload = json.loads(payload_text)

    except UnicodeDecodeError as error:
        logger.error(
            "Unable to decode MQTT payload on %s: %s",
            message.topic,
            error,
        )
        return

    except json.JSONDecodeError as error:
        logger.error(
            "Invalid JSON received on %s: %s",
            message.topic,
            error,
        )
        return

    is_valid, reason = validate_payload(payload)

    if not is_valid:
        logger.warning(
            "Rejected message | reason=%s | payload=%s",
            reason,
            payload,
        )
        return

    try:
        influx_manager.save_telemetry(payload)

        logger.info(
            "TELEMETRY STORED | device=%s",
            payload["device_id"],
        )

    except Exception as error:
        logger.exception(
            "Failed to store telemetry in InfluxDB: %s",
            error,
        )
        return

    try:
        states = rule_engine.evaluate(payload)

    except ValueError as error:
        logger.error(
            "Rule evaluation failed: %s",
            error,
        )
        return

    for parameter, state in states.items():
        alarm_result = alarm_manager.process(
            device_id=payload["device_id"],
            parameter=parameter,
            state=state,
        )

        event = event_manager.create_alarm_event(
            device_id=payload["device_id"],
            parameter=parameter,
            value=payload[parameter],
            alarm_result=alarm_result,
        )

        logger.info(
            "%s=%s | state=%s | count=%s | active=%s",
            parameter,
            payload[parameter],
            state,
            alarm_result["consecutive_count"],
            alarm_result["alarm_active"],
        )

        if event is not None:
            try:
                inserted_id = database_manager.save_event(event)

                logger.warning(
                    "EVENT STORED | MongoDB ID=%s | %s",
                    inserted_id,
                    event,
                )

            except Exception as error:
                logger.exception(
                    "Failed to store alarm event in MongoDB: %s",
                    error,
                )


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="python_edge_gateway",
    )

    client.on_connect = on_connect
    client.on_message = on_message

    logger.info("Connecting to MQTT broker")

    client.connect(
        BROKER_HOST,
        BROKER_PORT,
        keepalive=60,
    )

    logger.info("Starting edge gateway")

    try:
        client.loop_forever()

    except KeyboardInterrupt:
        logger.info("Stopping edge gateway")

    finally:
        client.disconnect()
        influx_manager.close()


if __name__ == "__main__":
    main()
