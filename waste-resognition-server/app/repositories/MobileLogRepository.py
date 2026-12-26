from typing import Any, Dict, List
from app.services.MongoDBServices import MongoDBService


class MobileLogRepository:
    def __init__(self, mongoDBService: MongoDBService):
        self.collectionName = "mobile_error_logs"
        self.collection = mongoDBService.get_db()[self.collectionName]

    async def create_log(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(log_data)
        result = self.collection.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        return doc

    async def fetch_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        cursor = self.collection.find().sort("created_at", -1).limit(limit)
        logs: List[Dict[str, Any]] = []
        for item in cursor:
            item["_id"] = str(item["_id"])
            logs.append(item)
        return logs
