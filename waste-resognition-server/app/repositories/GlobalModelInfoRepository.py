from app.services.MongoDBServices import MongoDBService
from app.models.GlobalModelInfo import GlobalModelInfo
from app.utils.DataUtil import pydantic_dict

class GlobalModelInfoRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.containerName = "global_model_info"
        self.database = mongoDBService.get_db()[self.containerName]

    def get_global_model_info(self):
        global_model_info = self.database.find_one()  
        return pydantic_dict(global_model_info) if global_model_info else None
    
    def create_global_model_info(self, model_info : GlobalModelInfo):
        self.database.insert_one(model_info.model_dump())
        return model_info

    def update_global_model_info(self, model_info):
        self.database.update_one({}, {"$set": model_info}, upsert=True)
        return model_info
    
    def delete_global_model_info(self):
        self.database.delete_many({})
        return {"message": "Global model information deleted."}