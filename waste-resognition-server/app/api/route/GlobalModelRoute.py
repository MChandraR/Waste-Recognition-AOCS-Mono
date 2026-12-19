import io

from PIL import Image
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.controller.GlobalModelController import GlobalModelController
from app.repositories import TrainingRepository
from app.services import GlobalModelInfoService
from app.services.GlobalModelService import GlobalModelService
from app.core.dependencies import getGlobalModelService, getTrainingSessionService
from app.controller.GlobalModelInfoController import GlobalModelInfoController
from app.core.dependencies import getGlobalModelInfoService
from app.core.dependencies import getGlobalModel
from app.core.dependencies import getClassifierParamService, getUserService, getAOCSService
from app.models.GlobalModel import GlobalModel
from app.models.WeightUpdateModel import WeightUpdateModel
from fastapi import Depends, File, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from app.core.dependencies import getModelEvaluationService
from app.services.TrainingSessionService import TrainingSessionService
from app.services.ModelEvaluationService import ModelEvaluationService
from app.services.ClassifierParamService import ClassifierParamService
from app.services.UserService import UserService
from app.services.AOCSService import AOCSService

security = HTTPBearer(auto_error=False)

def GlobalModelRoute(router):
    #Route for efficientnet backbone download
    @router.get("/api/model/download")
    async def download_global_model( response : Response, model : str = "global", globalModel : GlobalModel = Depends(getGlobalModel), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.getBackboneModelDownloadURL( response = response, globalModel=globalModel, modelType=model, auth=auth)
    
    @router.get("/api/model/classifier/save_param")
    async def save_classifier_param(globalModel : GlobalModel = Depends(getGlobalModel), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.saveClassifierParamFromGlobalModel(globalModel=globalModel, auth=auth)

    #Route for global model weight (classifier) download
    @router.get("/api/model/classifier/weight")    
    async def get_current_weight( response : Response, classifierParamSerivce = Depends(getClassifierParamService), globalModel : GlobalModel = Depends(getGlobalModel), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.getCurrentWeightForClient(response=response, classifierParamService = classifierParamSerivce, globalModel=globalModel, auth=auth)
    
    @router.delete("/api/model/classifier/weight/{id}")    
    async def delete_classifier_param( id:str, response : Response, classifierParamSerivce = Depends(getClassifierParamService), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.deleteClassifierParamById(id=id, response=response, classifierParamService = classifierParamSerivce, auth=auth)

    @router.post("/api/model/weights")
    async def update_param(response : Response, data : WeightUpdateModel, globalModelService : GlobalModelService = Depends(getGlobalModelService), trainingService : TrainingSessionService = Depends(getTrainingSessionService), globalModelInfoService : GlobalModelInfoService = Depends(getGlobalModelInfoService) , userService : UserService = Depends(getUserService), globalModel : GlobalModel = Depends(getGlobalModel), aocsService : AOCSService = Depends(getAOCSService), auth : HTTPAuthorizationCredentials = Depends(security) ):
        return await GlobalModelController.update_param( response,  data, globalModelService= globalModelService, trainingSessionService=trainingService, globalModelInfoService=globalModelInfoService, globalModel=globalModel, userService=userService, auth=auth, aocsService=aocsService)

    @router.get("/api/model/weights")
    async def get_weights(response : Response , globalModelService = Depends(getGlobalModelService), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.get_list_weight(response=response, globalModelService=globalModelService, auth=auth)
    
    @router.delete("/api/model/weights/{id}")
    async def delete_weight(id:str, response : Response , globalModelService = Depends(getGlobalModelService), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.deleteGlobalModelWeight(id=id, response=response, globalModelService=globalModelService, auth=auth)

    @router.get("/api/model/update")
    async def update_global_model(response : Response, globalModelService : GlobalModelService = Depends( getGlobalModelService ), trainingSessionService : TrainingSessionService = Depends(getTrainingSessionService), globalModelInfoService : GlobalModelInfoService = Depends(getGlobalModelInfoService), globalModel : GlobalModel = Depends(getGlobalModel) , aocsService : AOCSService = Depends(getAOCSService), auth:HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.updateGlobalModel(response=response,globalModelService= globalModelService, trainingSessionService=trainingSessionService, globalModelInfoService= globalModelInfoService, globalModel= globalModel, auth =auth, aocsService=aocsService)
    
    @router.get("/api/model/info")
    async def get_model_info(response : Response, globalModelInfoService = Depends(getGlobalModelInfoService),auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelInfoController.getModelInfo(response=response,auth=auth,globalModelInfoService=globalModelInfoService)
    
    @router.get("/api/model/evaluate")
    async def evaluate_model(response : Response, globalModel : GlobalModel = Depends(getGlobalModel), globalModelInfoService = Depends(getGlobalModelInfoService), modelEvaluationService:ModelEvaluationService = Depends(getModelEvaluationService), auth : HTTPAuthorizationCredentials = Depends(security)):
        return await GlobalModelController.evaluateModel(response=response, globalModel=globalModel, globalModelInfoService=globalModelInfoService, modelEvaluationService=modelEvaluationService, auth=auth)

    @router.post("/api/model/reload")
    async def reload_global_model(
        response: Response,
        globalModel: GlobalModel = Depends(getGlobalModel),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await GlobalModelController.reloadGlobalModel(
            response=response,
            globalModel=globalModel,
            auth=auth,
        )
    

    @router.get("/api/model/predict")
    async def predict(response : Response, fileUpload : UploadFile = File,  globalModel : GlobalModel = Depends(getGlobalModel)):
        contents = await fileUpload.read()
        img = Image.open(io.BytesIO(contents)).convert("RGB")
        return await run_in_threadpool(globalModel.predict, img)