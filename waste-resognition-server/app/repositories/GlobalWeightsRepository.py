from app.models.domain import WeightEntryModel
from app.services.MongoDBServices import MongoDBService
from app.models.WeightUpdateModel import WeightUpdateModel

class GlobalWeightsRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.mongoDBService = mongoDBService
        self.containerName = "global_weights"
        self.database = mongoDBService.get_db()[self.containerName]

    async def fetchAll(self, include_archive: bool = False):
        query = {} if include_archive else {"archived": {"$ne": 1}}
        return self.database.find(query)
    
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

    def archive_all(self) -> int:
        result = self.database.update_many(
            {"archived": {"$ne": 1}},
            {"$set": {"archived": 1}},
        )
        return result.modified_count
    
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