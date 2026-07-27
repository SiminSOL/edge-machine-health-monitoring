import json
import logging
import os
import time

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from edge.alarm_manager import AlarmManager
from edge.database_manager import DatabaseManager
from edge.device_config import load_devices
from edge.event_manager import EventManager
from edge.influx_manager import InfluxManager
from edge.notification_manager import NotificationManager
from edge.rule_engine import RuleEngine
from edge.validator import validate_payload


load_dotenv()

BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))

MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

MQTT_CONNECT_MAX_RETRIES = int(
    os.getenv("MQTT_CONNECT_MAX_RETRIES", "5")
)
MQTT_RETRY_DELAY_SECONDS = float(
    os.getenv("MQTT_RETRY_DELAY_SECONDS", "2")
)
MQTT_RETRY_MAX_DELAY_SECONDS = float(
    os.getenv("MQTT_RETRY_MAX_DELAY_SECONDS", "30")
)

NOTIFICATION_WEBHOOK_URL = os.getenv("NOTIFICATION_WEBHOOK_URL")
NOTIFICATION_TIMEOUT_SECONDS = float(
    os.getenv("NOTIFICATION_TIMEOUT_SECONDS", "5")
)
DEVICES = load_devices()

TOPIC_TO_DEVICE = {
    device["mqtt_topic"]: device
    for device in DEVICES.values()
}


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
notification_manager = NotificationManager(
    webhook_url=NOTIFICATION_WEBHOOK_URL,
    timeout_seconds=NOTIFICATION_TIMEOUT_SECONDS,
)


def on_connect(
    client,
    userdata,
    flags,
    reason_code,
    properties,
):
    if reason_code == 0:
        logger.info("Connected to MQTT broker")

        for topic in TOPIC_TO_DEVICE:
            result, message_id = client.subscribe(
                topic,
                qos=1,
            )

            if result == mqtt.MQTT_ERR_SUCCESS:
                logger.info(
                    "Subscribed to %s | message_id=%s",
                    topic,
                    message_id,
                )
            else:
                logger.error(
                    "Failed to subscribe to %s | result=%s",
                    topic,
                    result,
                )

    else:
        logger.error(
            "MQTT connection rejected: %s",
            reason_code,
        )


def on_disconnect(
    client,
    userdata,
    disconnect_flags,
    reason_code,
    properties,
):
    if reason_code == 0:
        logger.info("Disconnected cleanly from MQTT broker")
        return

    logger.warning(
        "Unexpected MQTT disconnection | reason=%s | "
        "automatic reconnect will be attempted",
        reason_code,
    )


def on_message(client, userdata, message):
    device_config = TOPIC_TO_DEVICE.get(message.topic)

    if device_config is None:
        logger.warning(
            "Rejected message from unconfigured topic: %s",
            message.topic,
        )
        return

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

    is_valid, reason = validate_payload(
        payload,
        device_config["sensors"],
    )

    if not is_valid:
        logger.warning(
            "Rejected message | reason=%s | payload=%s",
            reason,
            payload,
        )
        return

    expected_device_id = device_config["device_id"]

    if payload["device_id"] != expected_device_id:
        logger.warning(
            "Rejected message | topic=%s | "
            "expected_device=%s | received_device=%s",
            message.topic,
            expected_device_id,
            payload["device_id"],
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
            value=payload[parameter],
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

            else:
                if notification_manager.enabled:
                    try:
                        notification_manager.send_event(event)

                        logger.info(
                            "NOTIFICATION SENT | event=%s | "
                            "device=%s | parameter=%s",
                            event["event_type"],
                            event["device_id"],
                            event["parameter"],
                        )

                    except Exception as error:
                        logger.exception(
                            "Failed to send notification webhook: %s",
                            error,
                        )


def connect_with_retry(client: mqtt.Client) -> None:
    for attempt in range(
        1,
        MQTT_CONNECT_MAX_RETRIES + 1,
    ):
        try:
            result = client.connect(
                BROKER_HOST,
                BROKER_PORT,
                keepalive=60,
            )

            if result != mqtt.MQTT_ERR_SUCCESS:
                raise ConnectionError(
                    f"MQTT connect returned code {result}"
                )

            logger.info(
                "Initial MQTT connection request succeeded"
            )
            return

        except OSError as error:
            if attempt == MQTT_CONNECT_MAX_RETRIES:
                logger.error(
                    "MQTT connection failed after %s attempts: %s",
                    MQTT_CONNECT_MAX_RETRIES,
                    error,
                )
                raise

            delay = min(
                MQTT_RETRY_DELAY_SECONDS
                * (2 ** (attempt - 1)),
                MQTT_RETRY_MAX_DELAY_SECONDS,
            )

            logger.warning(
                "MQTT broker unavailable | attempt=%s/%s | "
                "retrying in %.1f seconds | error=%s",
                attempt,
                MQTT_CONNECT_MAX_RETRIES,
                delay,
                error,
            )

            time.sleep(delay)


def main():
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="python_edge_gateway",
    )

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=int(MQTT_RETRY_DELAY_SECONDS),
        max_delay=int(MQTT_RETRY_MAX_DELAY_SECONDS),
    )

    if bool(MQTT_USERNAME) != bool(MQTT_PASSWORD):
        raise ValueError(
            "MQTT_USERNAME and MQTT_PASSWORD must either both "
            "be set or both be omitted."
        )

    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(
            username=MQTT_USERNAME,
            password=MQTT_PASSWORD,
        )

    logger.info(
        "Connecting to MQTT broker at %s:%s",
        BROKER_HOST,
        BROKER_PORT,
    )

    connect_with_retry(client)

    logger.info("Starting edge gateway")

    try:
        client.loop_forever()

    except KeyboardInterrupt:
        logger.info("Stopping edge gateway")

    finally:
        client.disconnect()
        influx_manager.close()
        database_manager.close()

        logger.info("Edge gateway stopped")


if __name__ == "__main__":
    main()
