from fastapi import UploadFile, Response, status
from app.services.GoogleDriveService import GoogleDriveService
from app.services.DatasetService import DatasetService
from app.core.auth import verify_jwt_access_token
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.models.api_response.ResponseBody import ResponseBody
from app.services.GlobalModelInfoService import GlobalModelInfoService

bearer = HTTPBearer()

class FileStreamController:
    @staticmethod
    async def upload_file(response : Response, auth:HTTPAuthorizationCredentials, uploadFile: UploadFile, datasetService: DatasetService, globalModelInfoService : GlobalModelInfoService):
        user_id = verify_jwt_access_token(auth)["user_id"]
        response.status_code = 200
        try:
            result = await datasetService.upload_dataset_to_s3(uploadFile.file,f"{user_id}-{uploadFile.filename}", globalModelInforService=globalModelInfoService)
            return ResponseBody(
                status=response.status_code,
                message="Berhasil menggunggah dataset ke cloud"
            )
        except Exception as e:
            response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
            return ResponseBody(
                status=response.status_code,
                message=str(e)
            )
        

    @staticmethod
    async def download_dataset(version : str, datasetService : DatasetService):
        return datasetService.s3Service.download_directory(f"old/Pengujian Ke-27 E=5 Lr=0,001 5 Client (Balance Dataset)/datasets/v{version}", f"./client_dataset/{version}")

        
