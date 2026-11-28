from fastapi import Response, Depends
from app.services.ModelEvaluationService import ModelEvaluationService
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.dependencies import getModelEvaluationService
from app.controller.ModelEvaluationController import ModelEvaluationController

auth = HTTPBearer(auto_error=False)

def ModelEvaluationRoute(router):
    @router.get("/api/model/evaluation")
    async def get_model_evaluation(response : Response, auth : HTTPAuthorizationCredentials= Depends(auth), modelEvaluationService : ModelEvaluationService = Depends(getModelEvaluationService)):
        return await ModelEvaluationController.getModelEvaluationData(response=response, auth=auth, modelEvaluatoinService=modelEvaluationService)