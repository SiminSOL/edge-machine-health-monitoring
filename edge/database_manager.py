import logging
import os
import time
from typing import Any, Callable

from pymongo import MongoClient
from pymongo.errors import PyMongoError


logger = logging.getLogger(__name__)


class DatabaseManager:
    def __init__(self):
        self.mongodb_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017",
        )
        self.max_retries = int(
            os.getenv("MONGODB_MAX_RETRIES", "5")
        )
        self.retry_delay_seconds = float(
            os.getenv("MONGODB_RETRY_DELAY_SECONDS", "2")
        )

        self.client = MongoClient(
            self.mongodb_uri,
            serverSelectionTimeoutMS=3000,
        )

        self.db = self.client["edge_monitoring"]
        self.collection = self.db["alarm_events"]

        self._wait_until_ready()

    def _run_with_retry(
        self,
        operation: Callable[[], Any],
        operation_name: str,
    ) -> Any:
        for attempt in range(1, self.max_retries + 1):
            try:
                return operation()

            except PyMongoError as error:
                if attempt == self.max_retries:
                    logger.error(
                        "%s failed after %s attempts: %s",
                        operation_name,
                        self.max_retries,
                        error,
                    )
                    raise

                delay = self.retry_delay_seconds * (
                    2 ** (attempt - 1)
                )

                logger.warning(
                    "%s failed | attempt=%s/%s | "
                    "retrying in %.1f seconds | error=%s",
                    operation_name,
                    attempt,
                    self.max_retries,
                    delay,
                    error,
                )

                time.sleep(delay)

        raise RuntimeError(
            f"Unexpected retry loop exit: {operation_name}"
        )

    def _wait_until_ready(self) -> None:
        self._run_with_retry(
            operation=lambda: self.client.admin.command("ping"),
            operation_name="MongoDB connection",
        )

        logger.info("MongoDB is ready")

    def save_event(self, event: dict) -> Any:
        result = self._run_with_retry(
            operation=lambda: self.collection.insert_one(event),
            operation_name="MongoDB event insert",
        )

        return result.inserted_id

    def close(self) -> None:
        self.client.close()
