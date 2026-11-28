from fastapi import Response
from fastapi import Depends
from fastapi import UploadFile, File
from fastapi.routing import APIRouter
from app.controller.FileStreamController import FileStreamController
from app.services.DatasetService import DatasetService
from app.core.dependencies import getDatasetService, getGlobalModelInfoService
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.services.GlobalModelInfoService import GlobalModelInfoService

bearer = HTTPBearer(auto_error=False)

def FileStreamRoute(router: APIRouter): 
    @router.post("/api/dataset")
    async def upload_test(response : Response, file: UploadFile = File, auth: HTTPAuthorizationCredentials = Depends(bearer), datasetService: DatasetService = Depends(getDatasetService), globalModelInfoService  : GlobalModelInfoService = Depends(getGlobalModelInfoService)):
        return await FileStreamController.upload_file(response=response, auth=auth, uploadFile=file, datasetService=datasetService, globalModelInfoService = globalModelInfoService)

    @router.get("/api/dataset/{version}")
    async def download_dataset(version:str, datasetService = Depends(getDatasetService)):
        return await FileStreamController.download_dataset(version=version, datasetService=datasetService)