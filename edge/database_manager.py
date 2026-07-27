from pymongo import MongoClient


class DatabaseManager:
    def __init__(self):
        self.client = MongoClient(
            "mongodb://localhost:27017"
        )

        self.db = self.client["edge_monitoring"]

        self.collection = self.db["alarm_events"]

    def save_event(self, event: dict):
        result = self.collection.insert_one(event)

        return result.inserted_id
    def close(self) -> None:
        self.client.close()
