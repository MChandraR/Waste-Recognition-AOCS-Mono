from app.services.GoogleCloudService import GoogleCloudService
from app.services.GoogleDriveService import GoogleDriveService
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.S3_service import S3Service
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel

class DatasetService:
    def __init__(self, google_cloud_service: GoogleCloudService, s3_service : S3Service = None):
        self.google_cloud_service = google_cloud_service
        self.s3Service = s3_service

    async def upload_dataset_to_drive(self, file):
        return await GoogleDriveService.upload_to_drive(
            credentials=self.google_cloud_service.authenticate(),
            file=file,
            folder_id=self.google_cloud_service.folder_id
        )
    
    async def upload_dataset_to_s3(self, file, object_name, globalModelInforService : GlobalModelInfoService ):
        model_info : GlobalModelInfoModel = await globalModelInforService.getModelInfo()
        model_version = model_info["model_version"].split(".")[0]
        file.seek(0)
        return self.s3Service.upload_obj(
            file, bucket=self.s3Service.bucket_name, object_name=f"datasets/v{model_version}/${object_name}"
        )