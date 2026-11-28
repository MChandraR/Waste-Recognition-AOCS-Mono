from app.services.MongoDBServices import MongoDBService
from bson import ObjectId

class ClassifierParamRepository:
    def __init__(self, mongoDBSevice : MongoDBService):
        self.container_name = "classifier_param"
        self.database = mongoDBSevice.get_db()[self.container_name]

    def getAll(self):
        return self.database.find()
    
    def getLatest(self):
        return self.database.find_one(sort=[("_id", -1)])  
      
    def create(self, newParam):
        return self.database.insert_one(newParam)
    
    def delete_by_id(self, id : ObjectId):
        return self.database.delete_one({ "_id" : id})