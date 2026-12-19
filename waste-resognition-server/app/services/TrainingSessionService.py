from typing import List

from bson import ObjectId
import datetime
from app.models.domain.ServiceResult import ServiceResult
from app.repositories.TrainingRepository import TrainingRepository
from app.models.domain.TrainingSessionModel import TrainingSessionModel
from app.models.domain.TrainingLabelCount import TrainingLabelCount
from app.models.domain.TotalTrainingCountModel import TotalTrainingCountModel
from app.utils.DataUtil import mongo_to_dict

class TrainingSessionService:
    def __init__(self, training_repository: TrainingRepository):
        self.training_repository = training_repository

    async def checkTrainingSessionProgress(self):
        pipeline = [
            {
                "$match": {
                    "status": "pending"
                }
            },
            {
                "$addFields": {
                    "user_id_obj": { "$toObjectId": "$user_id" }
                }
            },
            {
                "$lookup": {
                    "from": "users",
                    "localField": "user_id_obj",
                    "foreignField": "_id",
                    "as": "user_info"
                }
            },
            {
                "$unwind": {
                    "path": "$user_info",
                    "preserveNullAndEmptyArrays": False
                }
            },
            {
                "$match": {
                    "user_info.is_assigned": True
                }
            },
            {
                "$facet": {
                    # Bagian ini menghitung dokumen training yang user-nya assigned
                    "total_data_training": [
                        { "$count": "count" }
                    ],
                    # Bagian ini mengambil total user assigned LANGSUNG dari koleksi users
                    "total_user_assigned": [
                        {
                            "$lookup": {
                                "from": "users",
                                "pipeline": [
                                    { "$match": { "is_assigned": True } },
                                    { "$count": "count" }
                                ],
                                "as": "all_assigned_users"
                            }
                        },
                        { "$unwind": "$all_assigned_users" },
                        { "$replaceRoot": { "newRoot": "$all_assigned_users" } },
                        { "$limit": 1 } # Kita hanya butuh satu angka total
                    ]
                }
            },
            {
                "$project": {
                    "total_data_training": { "$ifNull": [{ "$arrayElemAt": ["$total_data_training.count", 0] }, 0] },
                    "total_user_assigned": { "$ifNull": ["$total_user_assigned.count", 0] }
                }
            }
        ]

        # Cara eksekusi dan mendapatkan hasilnya
        result = list(self.training_repository.agregate(pipeline))
        final_stats = {}
        if result and len(result[0]["total_user_assigned"]) > 0 : 
            final_stats = {"total_data_training": result[0]["total_data_training"], "total_user_assigned": result[0]["total_user_assigned"][0]} if result else {"total_data_training": 0, "total_user_assigned": 0}
        elif result : 
            final_stats =  {"total_data_training": result[0]["total_data_training"], "total_user_assigned": -0}
        else :
            final_stats = {"total_data_training": 0, "total_user_assigned": 0}

        # Output: {'total_data_training': 150, 'total_user_assigned': 5}    
        return final_stats
        

    async def createTrainingSession(self, sessionData: TrainingSessionModel):
        return  self.training_repository.create(sessionData)
    
    async def getTotalCountOfTrainingSessionBasedOnStatus(self) -> TotalTrainingCountModel:
        totalTrainingCount = self.training_repository.agregate([
            {
                "$group": {
                    "_id": None,
                    "total_pending": {
                        "$sum": {"$cond": [{"$eq": ["$status", "pending"]}, 1, 0]}
                    },
                    "total_trained": {
                        "$sum": {"$cond": [{"$eq": ["$status", "trained"]}, 1, 0]}
                    }
                }
            }
        ]).to_list()

        return TotalTrainingCountModel(
            total_pending=totalTrainingCount[0]["total_pending"],
            total_trained=totalTrainingCount[0]["total_trained"]
        )
    
    async def fetchIdOfPendingSession(self) -> TrainingSessionModel:
        # Hanya ambil field weight_id supaya bisa mencocokkan global_weights._id
        cursor = self.training_repository.fetchByQueryandField({"status": "pending"}, {"weight_id": 1})
        pending_sessions = list(cursor)
        return mongo_to_dict(pending_sessions)

    async def fetchIdandLabelCountOfPendingSession(self) :
        # Ambil field weight_id, num_data, serta metadata AOCS (jika ada)
        cursor = self.training_repository.fetchByQueryandField(
            {"status": "pending"},
            {"weight_id": 1, "num_data": 1, "round_id": 1, "sampling_prob": 1, "client_weight": 1},
        )
        pending_sessions = list(cursor)
        return mongo_to_dict(pending_sessions)
    
    async def updateSessionStatus(self, session_id : List[ObjectId], new_status: str):
        self.training_repository.update_many(session_id, {"status": new_status})
    
    async def checkIfSessionPendingForUser(self, user_id: str) -> bool:
        trainingSessionCursor = self.training_repository.fetchByQueryandField({"status": "pending", "user_id": user_id}, {"weight_id": 1, "is_assigned" : 1})
        trainingSessionList = trainingSessionCursor.to_list(length=None)
        has_pending = len(trainingSessionList) > 0
        return has_pending
    
    async def getTrainingSessionForUser(self, user_id: str, user_role : str, status : str) -> List[TrainingSessionModel]:
        query = {}  
        if status and status != "" : query["status"] = status
        if user_id and user_id != "" and  user_role != "admin" : query["user_id"] = user_id
        trainingSessionCursor = self.training_repository.fetchByQuery(query=query)
        trainingSessionList = trainingSessionCursor.to_list() if trainingSessionCursor is not None  else [] 
        return [ 
            TrainingSessionModel(
                user_id=session["user_id"],
                session_id=str(session["_id"]),
                num_data = session["num_data"],
                label_count = session["label_count"],
                weight_id=str(session["weight_id"]),
                status=session["status"],
                init_loss=session["init_loss"],
                training_loss=session["training_loss"],
                final_loss=session["final_loss"],
                training_time=session["training_time"],
                memory_usage=session["memory_usage"],
                energy_usage=session["energy_usage"],
                model_version=session["model_version"],
                init_accuracy=session["init_accuracy"],
                final_accuracy=session["final_accuracy"],
                local_accuracy=session["local_accuracy"],
                created_at=session["created_at"]
            ) for session in
            mongo_to_dict(trainingSessionList) ]
    
    async def getTrainingProgress(self):
        pipeline = [
             {
                "$match" : {
                    "status" : "pending"
                }
            },
            {
                "$addFields": {
                    "user_id_obj": { "$toObjectId": "$user_id" }
                }
            },
            {
                "$lookup" : {
                    "from" : "users",
                    "localField" : "user_id_obj",
                    "foreignField" : "_id",
                    "as" : "user_info"
                }
            },
            {
                "$unwind" : {
                    "path" : "$user_info",
                    "preserveNullAndEmptyArrays" : True,
                }
            },
            {
                "$match" : {
                    "user_info.is_assigned" : True
                }
            },
            {
                "$project" : {
                    "_id" : 1,
                    "weight_id" : 1,
                    "num_data" : 1,
                    "label_count" : 1,
                    "init_loss" : 1,
                    "training_loss" : 1,
                    "final_loss" : 1,
                    "training_time" : 1,
                    "memory_usage" : 1,
                    "energy_usage" : 1,
                    "status" : 1,
                    "user_id" : 1,
                    "session_id" : 1,
                    "init_accuracy" : 1,
                    "final_accuracy" : 1,
                    "local_accuracy" : 1,
                    "model_version" : 1,
                    "created_at" : 1
                },
            },
            
            
        ]
        trainingProgress = self.training_repository.agregate(pipeline).to_list()
        trainingProgress = [
            {   
                **data,
                "session_id" : str(data["_id"]),
                "_id" : "",
                "created_at" : data["created_at"]
            }
            for data in trainingProgress
        ]
        return trainingProgress
    
    async def getDistributedLabelFromTraining(self) -> TrainingLabelCount:
        distributedLabelCount = self.training_repository.fetchByQueryandField( { "status" : "trained"}, { "label_count" : 1}).to_list()
        matrix = [ data["label_count"] for data in distributedLabelCount]

        distributedLabel = [sum(labelList) for labelList in zip(*matrix)]
        print(distributedLabel)

        return TrainingLabelCount(
            label_count=distributedLabel
        )
    

    #Fungsi buat validasi dan hanpu training session data based on id
    async def deleteTrainingDataById(self, id:str) -> ServiceResult:
        if id is None or not ObjectId.is_valid(id) : return ServiceResult(400, "Invalid id")

        deletedTrainingData = self.training_repository.delete({"_id" : ObjectId(id)})

        return ServiceResult[None](
            status=200 if deletedTrainingData else 500,
            message="Berhasil menghapus data training" if deletedTrainingData and deletedTrainingData.deleted_count > 0 else "Training data tidak ditemukan !"
        )