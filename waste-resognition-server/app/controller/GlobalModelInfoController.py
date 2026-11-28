from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.core.auth import verify_jwt_access_token
from app.models.api_request.ModelInfoRequestModel import ModelInfoRequestModel
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel
from app.models.api_response.ResponseBody import ResponseBody
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.DataUtil import pydantic_dict
from fastapi import Response, status

class GlobalModelInfoController:
    @staticmethod
    async def getModelInfo(response : Response, auth : HTTPAuthorizationCredentials ,globalModelInfoService : GlobalModelInfoService) -> ResponseBody[GlobalModelInfoModel]:
        verify_jwt_access_token(auth)
        modelInfo = await globalModelInfoService.getModelInfo()
        response.status_code = status.HTTP_200_OK if modelInfo else status.HTTP_400_BAD_REQUEST
        return ResponseBody[GlobalModelInfoModel](
            status=response.status_code,
            message="Sukses mengambil model info" if modelInfo else "Gagal mendapatkan informasi model global.",
            data=modelInfo
        )