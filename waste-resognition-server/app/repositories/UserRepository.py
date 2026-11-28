from bson import ObjectId

from app.services.MongoDBServices import MongoDBService
from app.models.domain.UserModel import UserModel

class UserRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.collectionName = "users"
        self.database = mongoDBService.get_db()[self.collectionName]

    def fetchAll(self):
        return self.database.find()

    def countUsers(self, query : dict = {}):
        return self.database.count_documents(query)
    
    def fetchByField(self, field: str, value: str):
        return self.database.find_one({ field : value})

    def fetchByQuery(self, query : dict):
        return self.database.find_one(query)
        
    def createUser(self, userData : UserModel):
        return self.database.insert_one(userData)

    def updateUser(self, filter, data):
       
        self.database.update_one(filter, data)

    def deleteUser(self, filter):
        self.database.delete_one(filter=filter)