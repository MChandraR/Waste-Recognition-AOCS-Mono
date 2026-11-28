from fastapi import Response, status
from fastapi.security import HTTPAuthorizationCredentials
from app.services.ModelEvaluationService import ModelEvaluationService
from app.models.api_response.ResponseBody import ResponseBody
from app.models.api_response.ModelEvaluationDataResponse import ModelEvaluationDataResponse

class ModelEvaluationController:
    @staticmethod
    async def getModelEvaluationData(response : Response, auth : HTTPAuthorizationCredentials, modelEvaluatoinService : ModelEvaluationService):
        modelEvaluationData = await modelEvaluatoinService.getAllModelEvaluationData()
        response.status_code = status.HTTP_200_OK if modelEvaluationData else status.HTTP_500_INTERNAL_SERVER_ERROR
        return ResponseBody[list[ModelEvaluationDataResponse]](
            status=response.status_code,
            message="Berhasil mengambil data evaluasi model" if modelEvaluationData else "Gagal mengambil data evaluasi model!",
            data=modelEvaluationData
        )