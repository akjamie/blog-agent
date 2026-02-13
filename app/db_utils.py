import datetime
from typing import Any, Dict, List

from pymongo import MongoClient

from app.config import settings


class DBHandler:
    def __init__(self):
        self.client = MongoClient(settings.MONGO_URI)
        self.db = self.client[settings.MONGO_DB_NAME]
        self.checkpoints = self.db["checkpoints"]
        self.blogs = self.db["blogs"]  # New metadata collection

    def upsert_blog(self, thread_id: str, data: Dict[str, Any]):
        """
        Creates or updates a blog metadata entry.
        """
        update_data = {"updated_at": datetime.datetime.now().isoformat(), **data}
        # If creating, set created_at
        self.blogs.update_one(
            {"thread_id": thread_id},
            {
                "$set": update_data,
                "$setOnInsert": {"created_at": datetime.datetime.now().isoformat()},
            },
            upsert=True,
        )

    def list_threads(self) -> List[Dict[str, Any]]:
        """
        Retrieves a summary of all blogs from the metadata collection.
        Fast and efficient.
        """
        # Sort by updated_at descending
        cursor = self.blogs.find().sort("updated_at", -1)
        return list(cursor)

    def delete_thread(self, thread_id: str):
        """Deletes all data associated with a thread (metadata + checkpoints)."""
        # 1. Delete metadata
        self.blogs.delete_one({"thread_id": thread_id})

        # 2. Delete checkpoints (LangGraph data)
        self.checkpoints.delete_many({"thread_id": thread_id})
        if "checkpoint_writes" in self.db.list_collection_names():
            self.db["checkpoint_writes"].delete_many({"thread_id": thread_id})


db_handler = DBHandler()
