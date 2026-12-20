from datetime import datetime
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
from app.services.AOCSService import AOCSService
from app.utils.DataUtil import base64decode,decode_bias, decode_weights_2d
from app.repositories.TrainingRepository import TrainingRepository
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel
from app.utils.DataUtil import mongo_to_dict
import asyncio
from app.utils.DateTimeUtil import get_current_timestamp
from app.config import settings

class GlobalModelService:
    def __init__(self, globalWeightRepository: GlobalWeightsRepository):
        self.globalWeightRepository = globalWeightRepository
        self.auto_update_model = settings.auto_update_model

    async def addUpdatedWeightToQueue(self, userId, param, trainingSessionService : TrainingSessionService, globalModelInfoService : GlobalModelInfoService, userService : UserService, globalModel : GlobalModel, aocsService : AOCSService = None) :
        isSessionPendingForUser = await trainingSessionService.checkIfSessionPendingForUser(userId["user_id"])
        isUserAssigned = await userService.checkIfUserIsAssigned(user_id=userId["user_id"])
        weight_id = ""
        training_id = ""
        
        if isUserAssigned is None:
            return 403, "User is not eligible or assigned for training !.", None
        elif isSessionPendingForUser == True :
            return 403, "User already has a pending training session. Please wait until it is processed before submitting new weights.", None
        else:
            # Validasi AOCS jika client mengirim round_id
            verified_sampling_prob = param.sampling_prob
            verified_client_weight = param.client_weight
            verified_update_norm = param.update_norm
            verified_aocs_selected = True
            aocs_round_id = param.round_id

            if aocs_round_id and aocsService is not None:
                _, participant, err_msg = aocsService.validate_and_get_selected_participant(
                    round_id=aocs_round_id,
                    user_id=userId["user_id"],
                )
                if err_msg is not None:
                    return 403, err_msg, None
                if participant:
                    verified_sampling_prob = participant.get("sampling_prob")
                    verified_client_weight = participant.get("client_weight")
                    verified_update_norm = participant.get("update_norm")
                    verified_aocs_selected = bool(participant.get("selected", False))

            try:
                model_info = await globalModelInfoService.getModelInfo()
                model_version = "-"
                if model_info and model_info.get("model_version"):
                    model_version = model_info["model_version"]
                newWeightEntry = await self.globalWeightRepository.createWeightEntry(param)
                session_payload = {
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
                }
                if aocs_round_id:
                    session_payload["round_id"] = aocs_round_id
                    session_payload["sampling_prob"] = verified_sampling_prob
                    session_payload["client_weight"] = verified_client_weight
                    session_payload["update_norm"] = verified_update_norm
                    session_payload["aocs_selected"] = verified_aocs_selected

                newWeight = await trainingSessionService.createTrainingSession(session_payload)
                if newWeightEntry is None or newWeight is None : return 500, "Cannot create new weight entry.", None
                weight_id = newWeightEntry["id"]
                training_id = str(newWeight.inserted_id)

                # === [DISABLED] Agregasi otomatis saat upload bobot (POST /api/model/weights) ===
                # Agregasi model sekarang HANYA dapat dilakukan secara manual melalui
                # GET /api/model/update (api.triggerAggregation / tombol "Trigger Weight Aggregation").
                # Blok auto-update di-koment agar tidak ada agregasi otomatis ketika klien
                # mengunggah bobot. Pembuatan entri bobot & training session tetap dijalankan
                # agar data tersedia saat agregasi manual dipicu.
                #
                # auto_update_enabled = (
                #     aocsService.get_config().get("auto_update_model", self.auto_update_model)
                #     if aocsService is not None
                #     else self.auto_update_model
                # )
                #
                should_trigger_aggregation = False
                if aocs_round_id and aocsService is not None:
                    all_selected_uploaded = aocsService.mark_weight_uploaded_and_check_ready(
                        round_id=aocs_round_id,
                        user_id=userId["user_id"],
                        weight_id=weight_id,
                        training_id=training_id,
                    )
                    # should_trigger_aggregation = auto_update_enabled and all_selected_uploaded
                else:
                    trainingSessionProgress = await trainingSessionService.checkTrainingSessionProgress()
                    # should_trigger_aggregation = bool(
                    #     auto_update_enabled
                    #     and trainingSessionProgress
                    #     and trainingSessionProgress["total_data_training"] == trainingSessionProgress["total_user_assigned"]
                    # )
                
                # if should_trigger_aggregation:
                #     print("Training telah memenuhi syarat, memulai proses agregasi model ")
                #     try:
                #         loop = asyncio.get_running_loop()
                #         loop.create_task(self.updateGlobalModel(trainingSessionService=trainingSessionService, globalModelInfoService=globalModelInfoService, globalModel=globalModel, aocsService=aocsService))
                #     except RuntimeError: 
                #         asyncio.run(self.updateGlobalModel(trainingSessionService=trainingSessionService, globalModelInfoService=globalModelInfoService, globalModel=globalModel, aocsService=aocsService))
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
    
    async def updateGlobalModel(self, trainingSessionService: TrainingSessionService, globalModelInfoService : GlobalModelInfoService,  globalModel : GlobalModel, aocsService : AOCSService = None):
        pendingTrainingSessions = await trainingSessionService.fetchIdandLabelCountOfPendingSession()
        session_by_weight_id = {str(data["weight_id"]): data for data in pendingTrainingSessions}
        listOfPendingWeightIds = [ObjectId(session["weight_id"]) for session in pendingTrainingSessions]
        listOfPendingId = [ObjectId(session["_id"]) for session in pendingTrainingSessions]
        print("Pending weight IDs:", listOfPendingWeightIds)  
        print("Pending session IDs:", listOfPendingId)  
        weightList =  mongo_to_dict( self.globalWeightRepository.fetchByQuery({"_id": {"$in": listOfPendingWeightIds}}).to_list())
       
        if not weightList:
            return 400,"No weight data available to update the global model."

        # Deteksi apakah pending sessions berasal dari round AOCS
        aocs_round_ids = {
            session.get("round_id")
            for session in pendingTrainingSessions
            if session.get("round_id")
        }
        use_aocs_aggregation = len(aocs_round_ids) > 0

        if use_aocs_aggregation:
            eta_g = aocsService.get_config()["eta_g"] if aocsService is not None else 1.0
            # Ambil state peserta terbaru dari dokumen round AOCS agar sinkron dengan re-selection
            round_participants_map: dict[tuple[str, str], dict] = {}
            if aocsService is not None:
                for r_id in aocs_round_ids:
                    r_doc = aocsService.repository.get_by_id(r_id)
                    if r_doc:
                        for p in r_doc.get("participants", []):
                            round_participants_map[(r_id, str(p.get("user_id")))] = p

            mapped_aocs_list = []
            for item in weightList:
                if item["_id"] not in session_by_weight_id:
                    continue
                sess = session_by_weight_id[item["_id"]]
                r_id = sess.get("round_id")
                u_id = str(sess.get("user_id", ""))
                live_p = round_participants_map.get((r_id, u_id)) if r_id else None

                is_selected = (
                    bool(live_p.get("selected", False))
                    if live_p is not None
                    else bool(sess.get("aocs_selected", True))
                )
                c_weight = (
                    live_p.get("client_weight")
                    if live_p is not None and live_p.get("client_weight") is not None
                    else sess.get("client_weight")
                )
                s_prob = (
                    live_p.get("sampling_prob")
                    if live_p is not None and live_p.get("sampling_prob") is not None
                    else sess.get("sampling_prob")
                )

                if not is_selected or c_weight is None or s_prob is None or float(s_prob) <= 0.0:
                    continue

                mapped_aocs_list.append(
                    {
                        "weights": decode_weights_2d(item["weights"], 6, 1280),
                        "bias": decode_bias(item["bias"]),
                        "client_weight": float(c_weight),
                        "sampling_prob": float(s_prob),
                    }
                )

            aocs_updates = globalModel.convertWeightsToAOCSUpdates(mapped_aocs_list)
            await asyncio.to_thread(globalModel.FederatedAveragingAOCS, aocs_updates, eta_g)
        else:
            mapped_weightList = [
                {
                    "weights": decode_weights_2d(item["weights"], 6, 1280),
                    "bias": decode_bias(item["bias"]),
                    "num_data": session_by_weight_id[item["_id"]]["num_data"]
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
        if globalModel.s3_service is not None:
            globalModel.s3_service.copy_object(source_key=f"models/v{version}/model.pth", dest_key="models/model.pth")
        await globalModelInfoService.updateModelInfo(globalModelnfo)

        if aocsService is not None:
            if aocs_round_ids:
                for r_id in aocs_round_ids:
                    aocsService.mark_round_completed(r_id)
            else:
                target_round = aocsService.repository.get_active_round() or aocsService.repository.get_latest_round()
                if target_round:
                    aocsService.mark_round_completed(str(target_round["_id"]))

        return 200, "Berhasil mengupdate model global (AOCS)" if use_aocs_aggregation else "Berhasil mengupdate model global"
    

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
        