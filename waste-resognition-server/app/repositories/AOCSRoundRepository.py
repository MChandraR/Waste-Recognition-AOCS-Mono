from typing import Optional
from bson import ObjectId
from app.services.MongoDBServices import MongoDBService


class AOCSRoundRepository:
    def __init__(self, mongoDBService: MongoDBService):
        self.mongoDBService = mongoDBService
        self.collection_name = "aocs_rounds"
        self.config_collection_name = "aocs_config"
        self.database = mongoDBService.get_db()[self.collection_name]
        self.config_database = mongoDBService.get_db()[self.config_collection_name]

    def get_active_round(self, include_archive: bool = False) -> Optional[dict]:
        query: dict = {"status": {"$in": ["collecting_norms", "collecting_weights"]}}
        if not include_archive:
            query["archived"] = {"$ne": 1}
        return self.database.find_one(query, sort=[("round_number", -1)])

    def get_latest_round(self, include_archive: bool = False) -> Optional[dict]:
        query: dict = {} if include_archive else {"archived": {"$ne": 1}}
        return self.database.find_one(query, sort=[("round_number", -1)])

    def archive_all(self) -> int:
        result = self.database.update_many(
            {"archived": {"$ne": 1}},
            {"$set": {"archived": 1}},
        )
        return result.modified_count

    def get_by_id(self, round_id: str) -> Optional[dict]:
        if not round_id or not ObjectId.is_valid(round_id):
            return None
        return self.database.find_one({"_id": ObjectId(round_id)})

    def create_round(self, round_doc: dict) -> dict:
        result = self.database.insert_one(round_doc)
        round_doc["_id"] = result.inserted_id
        return round_doc

    def update_round(self, round_id: ObjectId, update_fields: dict):
        return self.database.update_one({"_id": round_id}, {"$set": update_fields})

    def upsert_participant(self, round_id: ObjectId, participant: dict):
        # Replace existing participant entry for the same user_id, or append if new
        existing = self.database.find_one(
            {"_id": round_id, "participants.user_id": participant["user_id"]}
        )
        if existing:
            return self.database.update_one(
                {"_id": round_id, "participants.user_id": participant["user_id"]},
                {"$set": {"participants.$": participant}},
            )
        return self.database.update_one(
            {"_id": round_id},
            {"$push": {"participants": participant}},
        )

    def mark_participant_weight_uploaded(
        self, round_id: ObjectId, user_id: str, weight_id: str, training_id: str
    ):
        return self.database.update_one(
            {"_id": round_id, "participants.user_id": user_id},
            {
                "$set": {
                    "participants.$.weight_uploaded": True,
                    "participants.$.weight_id": weight_id,
                    "participants.$.training_id": training_id,
                }
            },
        )

    def remove_participant(self, round_id: ObjectId, user_id: str):
        return self.database.update_one(
            {"_id": round_id},
            {"$pull": {"participants": {"user_id": user_id}}},
        )

    def get_config(self) -> Optional[dict]:
        return self.config_database.find_one({"_id": "default"})

    def save_config(self, config_doc: dict):
        return self.config_database.update_one(
            {"_id": "default"},
            {"$set": config_doc},
            upsert=True,
        )
