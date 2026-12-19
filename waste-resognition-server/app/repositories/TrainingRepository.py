from app.services.MongoDBServices import MongoDBService
from app.models.domain.TrainingSessionModel import TrainingSessionModel

class TrainingRepository:
    def __init__(self, mongoDBService: MongoDBService):
        self.containerName = "training_sessions"
        self.database = mongoDBService.get_db()[self.containerName]

    def fetchAll(self, include_archive: bool = False):
        query = {} if include_archive else {"archived": {"$ne": 1}}
        return self.database.find(query)
    
    def create(self, sessionData: TrainingSessionModel):
        result = self.database.insert_one(sessionData)
        return result
    
    def agregate(self, query):
        return  self.database.aggregate(query)
    
    def fetchByField(self, field: str, value: str, include_archive: bool = False):
        query = {field: value}
        if not include_archive:
            query["archived"] = {"$ne": 1}
        return self.database.find(query)

    def fetchByQuery(self, query: dict, include_archive: bool = False):
        q = dict(query)
        if not include_archive:
            q["archived"] = {"$ne": 1}
        return self.database.find(q)
    
    def fetchByQueryandField(self, query: dict, field: dict, include_archive: bool = False):
        q = dict(query)
        if not include_archive:
            q["archived"] = {"$ne": 1}
        return self.database.find(q, field)
    
    def update_many(self, session_id, column_value_dict):
        return self.database.update_many({"_id": {"$in": session_id}}, {"$set": column_value_dict}) 
    
    def delete(self, query : dict):
        return self.database.delete_one(query)