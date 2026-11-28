from app.services.MongoDBServices import MongoDBService

class SessionRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.collectionName = "sessions"
        self.database = mongoDBService.get_db()[self.collectionName]

    async def fetchAll(self):
        return self.database.find()
    
    async def fetchByField(self, field: str, value: str):
        return self.database.find_one({ field : value})
        
    async def createSession(self, user_id: str, token : str, created_at: int, expires_at: int):
        user = {
            "user_id" : user_id,
            "token" : token,
            "created_at": created_at,
            "expires_at": expires_at
        }
        self.database.insert_one(user)
        return user