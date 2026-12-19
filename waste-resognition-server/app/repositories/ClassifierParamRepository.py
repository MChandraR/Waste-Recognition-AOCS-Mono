from app.services.MongoDBServices import MongoDBService
from bson import ObjectId

class ClassifierParamRepository:
    def __init__(self, mongoDBSevice : MongoDBService):
        self.container_name = "classifier_param"
        self.database = mongoDBSevice.get_db()[self.container_name]

    def getAll(self, include_archive: bool = False):
        query = {} if include_archive else {"archived": {"$ne": 1}}
        return self.database.find(query)
    
    def getLatest(self, include_archive: bool = False):
        query = {} if include_archive else {"archived": {"$ne": 1}}
        return self.database.find_one(query, sort=[("_id", -1)])  
      
    def create(self, newParam):
        return self.database.insert_one(newParam)
    
    def delete_by_id(self, id : ObjectId):
        return self.database.delete_one({ "_id" : id})