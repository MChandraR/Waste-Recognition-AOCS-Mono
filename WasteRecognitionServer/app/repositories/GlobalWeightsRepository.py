from app.models.domain import WeightEntryModel
from app.services.MongoDBServices import MongoDBService
from app.models.WeightUpdateModel import WeightUpdateModel

class GlobalWeightsRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.mongoDBService = mongoDBService
        self.containerName = "global_weights"
        self.database = mongoDBService.get_db()[self.containerName]

    async def fetchAll(self) :
        return self.database.find()
    
    def fetchByField(self, field: str, value: str):
        return self.database.find({field: value})
    
    def fetchByQuery(self, query: dict):
        return self.database.find(query)
    
    async def createWeightEntry(self, newEntry : WeightUpdateModel ) -> WeightEntryModel:
        weight_entry = {
            "weights": newEntry.weights, # String Base64
            "bias": newEntry.bias,       # String Base64
        }
    
        result =  self.database.insert_one(weight_entry)
  
        weight_entry["id"] = str(result.inserted_id)
        
        return weight_entry
    
    async def fetchLatest(self):
        return self.database.find_one(sort=[('_id', -1)])
    
    async def updateLatest(self, weights: str, bias: str):
        latest_entry = await self.fetchLatest()
        if latest_entry:
            latest_entry['weights'] = weights
            latest_entry['bias'] = bias
            await self.database.replace_one({'_id': latest_entry['_id']}, latest_entry)
            return latest_entry
        else:
            return await self.createWeightEntry(weights, bias)

    async def updateStatus(self, entry_id, new_status):
        await self.database.update_one({'_id': entry_id}, {'$set': {'status': new_status}})
        
    async def deleteAll(self):
        return self.database.delete_many({})
    
    def deleteOne(self, query : dict):
        return self.database.delete_one(query)