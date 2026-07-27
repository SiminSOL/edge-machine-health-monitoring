import os
from typing import Any

from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS


load_dotenv()


class InfluxManager:
    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        org: str | None = None,
        bucket: str | None = None,
    ):
        resolved_url = url or os.getenv(
            "INFLUXDB_URL",
            "http://localhost:8086",
        )
        resolved_token = token or os.getenv("INFLUXDB_TOKEN")
        resolved_org = org or os.getenv(
            "INFLUXDB_ORG",
            "edge-monitoring",
        )
        resolved_bucket = bucket or os.getenv(
            "INFLUXDB_BUCKET",
            "telemetry",
        )

        if not resolved_token:
            raise ValueError(
                "INFLUXDB_TOKEN is not configured. "
                "Add it to the local .env file."
            )

        self.org = resolved_org
        self.bucket = resolved_bucket

        self.client = InfluxDBClient(
            url=resolved_url,
            token=resolved_token,
            org=resolved_org,
        )

        self.write_api = self.client.write_api(
            write_options=SYNCHRONOUS
        )

    def save_telemetry(self, telemetry: dict[str, Any]) -> None:
        point = (
            Point("machine_telemetry")
            .tag("device_id", telemetry["device_id"])
            .field("temperature", float(telemetry["temperature"]))
            .field("pressure", float(telemetry["pressure"]))
            .field("flow", float(telemetry["flow"]))
            .time(
                telemetry["timestamp"],
                WritePrecision.NS,
            )
        )

        self.write_api.write(
            bucket=self.bucket,
            org=self.org,
            record=point,
        )

    def close(self) -> None:
        self.client.close()
