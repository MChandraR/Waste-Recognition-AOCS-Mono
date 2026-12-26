import os
from fastapi import status
from fastapi.responses import FileResponse, StreamingResponse, RedirectResponse, Response
from app.models.WeightUpdateModel import WeightUpdateModel
from app.models.api_response.ClassifierUpdateResponse import ClassifierUpdateResponse
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel
from app.models.api_response.GlobalModelWeightDeleteionResponse import GlobalModelWeightDeletionResponse
from app.models.api_response.WeightAddResponse import WeightAddResponse
from app.models.api_response.ResponseBody import ResponseBody
from app.models.domain.ServiceResult import ServiceResult
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.GlobalModelService import GlobalModelService
from app.core.dependencies import getGlobalModel 
from app.core.auth import verify_jwt_access_token
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.exceptions import HTTPException
from app.models.domain.ClassifierParamModel import ClassifierParamModel
from app.models.GlobalModel import GlobalModel
from app.models.domain.ModelEvaluation import ModelEvaluation
from app.services.TrainingSessionService import TrainingSessionService
from app.services.ModelEvaluationService import ModelEvaluationService
from app.services.UserService import UserService
from app.services.ClassifierParamService import ClassifierParamService
from app.services.AOCSService import AOCSService
from app.services.BackgroundJobService import job_manager
from app.models.RawWeightModel import RawWeightModel
from fastapi.concurrency import run_in_threadpool

class GlobalModelController:
    @staticmethod
    async def getLatestWeight(globaModelService : GlobalModelService):
        return  await globaModelService.getLatestWeight()

    #Fungsi for donwload classifier weights and bias
    @staticmethod
    async def getCurrentWeightForClient(response : Response, classifierParamService : ClassifierParamService, globalModel : GlobalModel = None, auth : HTTPAuthorizationCredentials = None):
        verify_jwt_access_token(auth)
        classifierParams = await classifierParamService.getLatestClassifierParam()
        if classifierParams is None and globalModel is not None:
            await globalModel.saveClassifierParams()
            classifierParams = await classifierParamService.getLatestClassifierParam()
        response.status_code = status.HTTP_200_OK if classifierParams else status.HTTP_400_BAD_REQUEST
        return ResponseBody[ClassifierParamModel](
            status=response.status_code,
            message="Berhasil mendapatkan Classifier parameter " if classifierParams else "Gagal mendapatkan data classifier param",
            data=classifierParams
        )
    
    @staticmethod
    async def deleteClassifierParamById(id:str, response : Response, classifierParamService : ClassifierParamService,  auth : HTTPAuthorizationCredentials = None):
        verify_jwt_access_token(auth, True)
        delete_classifier_param = await classifierParamService.deleteClassifierParamById(id)
        response.status_code = status.HTTP_200_OK if delete_classifier_param else status.HTTP_400_BAD_REQUEST
        return ResponseBody(
            status = response.status_code,
            message= "Berhasil menghapus classifier param" if delete_classifier_param else "Gagal menghapus classifier param ",
        )

    
    async def get_list_weight(response : Response, globalModelService :  GlobalModelService, auth : HTTPAuthorizationCredentials):
        verify_jwt_access_token(auth=auth, adminonly=True)
        all_weights = await globalModelService.getAllWeights()
        response.status_code = status.HTTP_200_OK if all_weights is not None else status.HTTP_400_BAD_REQUEST
        return ResponseBody[list[RawWeightModel]](
            status=response.status_code,
            message="Berhasil mengambil data weights" if all_weights else "Gagal mendapatkan data bobot",
            data=all_weights
        )

    @staticmethod
    async def update_param(response :Response, data: WeightUpdateModel, globalModelService : GlobalModelService, trainingSessionService : TrainingSessionService, globalModelInfoService : GlobalModelInfoService, userService : UserService, globalModel : GlobalModel, auth : HTTPAuthorizationCredentials = None, aocsService : AOCSService = None):
        userId = verify_jwt_access_token(auth)
       
        status_code, message, data = await globalModelService.addUpdatedWeightToQueue(userId,  param=data, trainingSessionService=trainingSessionService, globalModelInfoService=globalModelInfoService, userService=userService,  globalModel = globalModel, aocsService=aocsService)
        response.status_code = status_code

        return ResponseBody[WeightAddResponse](
            status=response.status_code,
            message=message,
            data=data
        )
    
    @staticmethod
    async def donwloadGlobalModel( globalModel : GlobalModel, modelType : str = "global", auth : HTTPAuthorizationCredentials = None):
        verify_jwt_access_token(auth)  # Pastikan untuk memverifikasi token sebelum mengizinkan download
        
        if globalModel.s3_service :
            buffer = globalModel.getBackboneModdel()
            if buffer :
                s3_object = globalModel.s3_service.s3_client.head_object(
                    Bucket=globalModel.s3_service.bucket_name, 
                    Key="models/backbone.ptl"
                )
                file_size = s3_object['ContentLength']
                return StreamingResponse(
                    buffer, 
                    media_type="application/octet-stream",
                    headers={
                        "Content-Disposition": f"attachment; filename=backbone.ptl",
                        "Content-Length": str(file_size)
                    }
                )
        
        
        file_path = "model/global_model.ptl" if modelType == "global" else "model/backbone.ptl"
        if not os.path.exists(file_path):
            return {"error": "File not found"}

        return FileResponse(
            path=file_path, 
            filename="model_terbaru.ptl", 
            media_type="application/octet-stream"
        )
       
    
    @staticmethod
    async def updateGlobalModel(response : Response, globalModelService : GlobalModelService, trainingSessionService : TrainingSessionService, globalModelInfoService :GlobalModelInfoService,  globalModel : getGlobalModel, auth : HTTPAuthorizationCredentials, aocsService : AOCSService = None):
        verify_jwt_access_token(auth, adminonly=True)

        async def _run_aggregation(update_progress):
            update_progress(15, "Collecting client weights & preparing AOCS aggregation...")
            status_code, message = await globalModelService.updateGlobalModel(
                trainingSessionService,
                globalModelInfoService,
                globalModel,
                aocsService=aocsService,
            )
            update_progress(95, "Finalizing global model update...")
            if status_code >= 400:
                raise RuntimeError(message)
            return {"status_code": status_code, "message": message}

        job_info = job_manager.start_job("AGGREGATION", _run_aggregation)
        response.status_code = status.HTTP_202_ACCEPTED
        return ResponseBody(
            status=response.status_code,
            message=job_info["message"],
            data=job_info,
        )
    
    @staticmethod
    async def evaluateModel(response : Response, globalModel: GlobalModel, globalModelInfoService : GlobalModelInfoService, modelEvaluationService:ModelEvaluationService, auth : HTTPAuthorizationCredentials):
        verify_jwt_access_token(auth, adminonly=True)

        async def _run_evaluation(update_progress):
            update_progress(10, "Loading test dataset & preparing evaluation...")
            evaluationResult = await run_in_threadpool(lambda: globalModel.evaluateModel(progress_callback=update_progress))
            if not evaluationResult:
                raise RuntimeError("Gagal melakukan evaluasi model di server.")
            update_progress(75, "Saving evaluation metrics & confusion matrix...")
            globalModelnfo = await globalModelInfoService.getModelInfo()
            latest_agg_round = modelEvaluationService.modelEvaluationRepository.database.database["aocs_rounds"].find_one(
                {"status": "completed"},
                sort=[("completed_at", -1), ("updated_at", -1), ("created_at", -1)],
            )
            aocs_round_id = str(latest_agg_round["_id"]) if latest_agg_round else None
            await modelEvaluationService.createModelEvaluation(
                evaluationResult["loss"],
                evaluationResult["confusion_matrix"],
                globalModelInfoService=globalModelInfoService,
                aocs_round_id=aocs_round_id,
            )
            await globalModelInfoService.updateModelInfo(GlobalModelInfoModel(
                id="",
                model_name="EfficientNetB0",
                model_version=str(globalModelnfo["model_version"]),
                accuracy=str(evaluationResult["accuracy"]),
                f1_score=str(evaluationResult.get("f1_score", 0)),
                error_rate=str(evaluationResult.get("error_rate", 0)),
                last_updated=str(evaluationResult["timestamp"]),
            ))
            return {
                "accuracy": evaluationResult.get("accuracy"),
                "loss": evaluationResult.get("loss"),
                "f1_score": evaluationResult.get("f1_score"),
            }

        job_info = job_manager.start_job("EVALUATION", _run_evaluation)
        response.status_code = status.HTTP_202_ACCEPTED
        return ResponseBody(
            status=response.status_code,
            message=job_info["message"],
            data=job_info,
        )
    
    @staticmethod
    async def saveClassifierParamFromGlobalModel(globalModel : GlobalModel, auth : HTTPAuthorizationCredentials):
        verify_jwt_access_token(auth, adminonly=True)
        save_classifier_param = await globalModel.saveClassifierParams()
        return ResponseBody[ClassifierUpdateResponse](
            status=200,
            message="Berhasil menyimpan classifier param dari model global !",
            data ={
                "id" : str(save_classifier_param.inserted_id)
            }

        )
    
    @staticmethod
    async def getBackboneModelDownloadURL(response : Response, globalModel : GlobalModel, modelType : str = "global", auth : HTTPAuthorizationCredentials = None):
        verify_jwt_access_token(auth)  
        key_name = "models/backbone.ptl" if modelType == "global" else "models/backbone.ptl" # Sesuaikan logic path Anda

        if globalModel.s3_service:
            try:
                
                presigned_url = globalModel.s3_service.s3_client.generate_presigned_url(
                    ClientMethod='get_object',
                    Params={
                        'Bucket': globalModel.s3_service.bucket_name,
                        'Key': key_name,
                        'ResponseContentDisposition': 'attachment; filename=backbone.ptl' 
                    },
                    ExpiresIn=3600
                )

                return RedirectResponse(url=presigned_url)
                
            except Exception as e:
                response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
                ResponseBody(
                    status=response.status_code,
                    message=f"Tidak bisa mendapatkan file url untuk ${key_name}"
                )
        
        file_path = "model/global_model.ptl" if modelType == "global" else "model/backbone.ptl"
        if not os.path.exists(file_path):
            response.status_code = status.HTTP_404_NOT_FOUND
            ResponseBody(
                status=response.status_code,
                message=f"Tidak bisa mendapatkan file url untuk ${key_name}"
            )

        return FileResponse(
            path=file_path, 
            filename="model_terbaru.ptl", 
            media_type="application/octet-stream"
        )
    

    #Fungsi untuk delete global model weight based on id
    async def deleteGlobalModelWeight(id : str, response : Response, globalModelService : GlobalModelService, auth : HTTPAuthorizationCredentials ):
        verify_jwt_access_token(auth, adminonly=True)

        deleted_global_weight : ServiceResult[GlobalModelWeightDeletionResponse]= await globalModelService.deleteGlobalModelWeightById(id)

        response.status_code = deleted_global_weight.status
    
        return ResponseBody[GlobalModelWeightDeletionResponse](
            status=response.status_code,
            message=deleted_global_weight.message,
            data = deleted_global_weight.data
        )

    @staticmethod
    async def reloadGlobalModel(
        response: Response,
        globalModel: GlobalModel,
        auth: HTTPAuthorizationCredentials,
    ):
        import asyncio

        verify_jwt_access_token(auth, adminonly=True)
        reload_info = await asyncio.to_thread(globalModel.reload_model)
        await globalModel.saveClassifierParams()
        response.status_code = status.HTTP_200_OK
        return ResponseBody[dict](
            status=response.status_code,
            message="Berhasil memuat ulang global model ke memori server.",
            data=reload_info,
        )
