from datetime import datetime
import os
from bson import ObjectId
from app.models.api_response.GlobalModelWeightDeleteionResponse import GlobalModelWeightDeletionResponse
from app.models.domain.ServiceResult import ServiceResult
from app.repositories.GlobalWeightsRepository import GlobalWeightsRepository
from app.helper.GlobalModelError import InvalidGlobalModelParamError
from app.models.RawWeightModel import RawWeightModel
from app.models.GlobalModel import GlobalModel
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.TrainingSessionService import TrainingSessionService
from app.services.UserService import UserService
from app.utils.DataUtil import base64decode,decode_bias, decode_weights_2d
from app.repositories.TrainingRepository import TrainingRepository
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel
from app.utils.DataUtil import mongo_to_dict
import asyncio
from dotenv import load_dotenv

from app.utils.DateTimeUtil import get_current_timestamp

class GlobalModelService:
    def __init__(self, globalWeightRepository: GlobalWeightsRepository):
        self.globalWeightRepository = globalWeightRepository
        load_dotenv()
        self.auto_update_model = os.getenv("AUTO_UPDATE_MODEL", "false").lower() == "true"

    async def addUpdatedWeightToQueue(self, userId, param, trainingSessionService : TrainingSessionService, globalModelInfoService : GlobalModelInfoService, userService : UserService, globalModel : GlobalModel) :
        isSessionPendingForUser = await trainingSessionService.checkIfSessionPendingForUser(userId["user_id"])
        isUserAssigned = await userService.checkIfUserIsAssigned(user_id=userId["user_id"])
        weight_id = ""
        training_id = ""
        
        if isUserAssigned is None:
            return 403, "User is not eligible or assigned for training !.", None
        elif isSessionPendingForUser == True :
            return 403, "User already has a pending training session. Please wait until it is processed before submitting new weights.", None
        else:
            try:
                model_info = await globalModelInfoService.getModelInfo()
                model_version = "-"
                if model_info and model_info.get("model_version"):
                    model_version = model_info["model_version"]
                newWeightEntry = await self.globalWeightRepository.createWeightEntry(param)
                newWeight =  await trainingSessionService.createTrainingSession({
                    "user_id":  userId["user_id"],
                    "weight_id": newWeightEntry["id"], 
                    "num_data" : param.num_sample,
                    "label_count" : param.label_count,
                    "init_loss" : param.init_loss,
                    "training_loss" : param.training_loss,
                    "final_loss" : param.final_loss,
                    "status": "pending",
                    "learning_rate" : param.learning_rate,
                    "training_time" : param.training_time,
                    "memory_usage" : param.memory_usage,
                    "energy_usage" : param.energy_usage,
                    "model_version" : model_version,
                    "init_accuracy" : param.init_accuracy,
                    "final_accuracy" : param.final_accuracy,
                    "local_accuracy" : param.local_accuracy,
                    "created_at" : get_current_timestamp()
                })
                if newWeightEntry is None or newWeight is None : return 500, "Cannot create new weight entry.", None
                weight_id = newWeightEntry["id"]
                training_id = str(newWeight.inserted_id)

                trainingSessionProgress = await trainingSessionService.checkTrainingSessionProgress()
                if  self.auto_update_model and  trainingSessionProgress and  trainingSessionProgress["total_data_training"] == trainingSessionProgress["total_user_assigned"]:
                    print("Training telah memenuhi syarat, memulai proses agregasi model ")
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(self.updateGlobalModel(trainingSessionService=trainingSessionService, globalModelInfoService=globalModelInfoService, globalModel=globalModel))
                    except RuntimeError: 
                        asyncio.run(self.updateGlobalModel(trainingSessionService=trainingSessionService, globalModelInfoService=globalModelInfoService, globalModel=globalModel))
            except Exception as e:
                print("Error adding updated weight to queue:", str(e))
                return 500, "Failed to add updated weight to queue due to an internal error.", None
        return 201, "Weights added to queue successfully.", { "weight_id": weight_id , "training_id" : training_id}
        
    async def getAllWeights(self) -> list[RawWeightModel]:
        weightDataList = await self.globalWeightRepository.fetchAll()

        mapped_result = [
            {
                "id": str(item["_id"]), # Sertakan ID agar bisa dilacak
                "weights": decode_weights_2d(item["weights"], 6, 1280),
                "bias": decode_bias(item["bias"]),
                "created_at": item.get("created_at") # Opsional: sertakan waktu
            }
            for item in weightDataList # <-- Loop di sini
        ]
        
        return mapped_result
    
    async def getLatestWeight(self) -> RawWeightModel:
        data = await self.globalWeightRepository.fetchLatest()
        mapped = {
                "weights":data["weights"],
                "bias":data["bias"],
            }
        return mapped
    
    async def updateGlobalModel(self, trainingSessionService: TrainingSessionService, globalModelInfoService : GlobalModelInfoService,  globalModel : GlobalModel):
        pendingTrainingSessions = await trainingSessionService.fetchIdandLabelCountOfPendingSession()
        pair_of_weightid_and_data_count = {str(data["weight_id"]) : data["num_data"] for data in pendingTrainingSessions}
        listOfPendingWeightIds = [ObjectId(session["weight_id"]) for session in pendingTrainingSessions]
        listOfPendingId = [ObjectId(session["_id"]) for session in pendingTrainingSessions]
        print("Pending weight IDs:", listOfPendingWeightIds)  
        print("Pending session IDs:", listOfPendingId)  
        weightList =  mongo_to_dict( self.globalWeightRepository.fetchByQuery({"_id": {"$in": listOfPendingWeightIds}}).to_list())
       
        if not weightList:
            return 400,"No weight data available to update the global model."

        mapped_weightList = [
            {
                "weights": decode_weights_2d(item["weights"], 6, 1280),
                "bias": decode_bias(item["bias"]),
                "num_data": pair_of_weightid_and_data_count[item["_id"]]
            }
            for item in weightList
        ]

        client_state_dict_list = globalModel.convertWeightsToTensor(mapped_weightList)
        await asyncio.to_thread(globalModel.FederatedAveraging, client_state_dict_list)
        await trainingSessionService.updateSessionStatus(listOfPendingId, "trained")
        globalModelnfo = await globalModelInfoService.getModelInfo()
        version = int(globalModelnfo["model_version"].split(".")[0]) + 1
        globalModelnfo["model_version"] = f"{version}.0.0"
        await asyncio.to_thread(globalModel.saveTorchModel, object_name=f"models/v{version}/model.pth")
        globalModel.s3_service.copy_object(source_key=f"models/v{version}/model.pth", dest_key="models/model.pth")
        #await asyncio.to_thread(globalModel.saveTorchModel, object_name =f"models/model.pth")
        await globalModelInfoService.updateModelInfo(globalModelnfo)

        return 200, "Berhasil mengupdate model global"
    

    #Fungsi dari service untuk validasi dan delete global model weight
    async def deleteGlobalModelWeightById(self, id : str) -> ServiceResult[GlobalModelWeightDeletionResponse]:
        if id is None or not ObjectId.is_valid(id) : ServiceResult[GlobalModelWeightDeletionResponse](status=200, message="Id tidak valid")

        deleted_data = self.globalWeightRepository.deleteOne({"_id" : ObjectId(id)})

        return ServiceResult[GlobalModelWeightDeletionResponse](
            status=200,
            message="Berhasil menghapus bobot model global" if deleted_data and deleted_data.deleted_count > 0 else "Tidak ada data yang dihapus ",
            data={
                "id" : str(id),
                "deleted_count" : deleted_data.deleted_count if deleted_data else 0
            }
        )
        