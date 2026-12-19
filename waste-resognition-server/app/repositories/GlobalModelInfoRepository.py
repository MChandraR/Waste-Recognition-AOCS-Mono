from app.services.MongoDBServices import MongoDBService
from app.models.GlobalModelInfo import GlobalModelInfo
from app.utils.DataUtil import pydantic_dict

class GlobalModelInfoRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.containerName = "global_model_info"
        self.database = mongoDBService.get_db()[self.containerName]

    def get_global_model_info(self, include_archive: bool = False):
        query = {} if include_archive else {"archived": {"$ne": 1}}
        global_model_info = self.database.find_one(query, sort=[("_id", -1)])
        return pydantic_dict(global_model_info) if global_model_info else None

    def archive_all(self) -> int:
        result = self.database.update_many(
            {"archived": {"$ne": 1}},
            {"$set": {"archived": 1}},
        )
        return result.modified_count
    
    def create_global_model_info(self, model_info : GlobalModelInfo):
        self.database.insert_one(model_info.model_dump())
        return model_info

    def update_global_model_info(self, model_info):
        self.database.update_one({"archived": {"$ne": 1}}, {"$set": model_info}, upsert=True)
        return model_info
    
    def delete_global_model_info(self):
        self.database.delete_many({})
        return {"message": "Global model information deleted."}