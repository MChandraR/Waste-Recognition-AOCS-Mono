from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload 
from google.oauth2.credentials import Credentials
from fastapi import UploadFile

class GoogleDriveService:
    # @staticmethod
    # async def upload_to_drive(credentials:Credentials, file_path, file_name, folder_id=None):
    #     try:
    #         service = build('drive', 'v3', credentials=credentials)
    #         file_metadata = {'name': file_name}
    #         if folder_id:
    #             file_metadata['parents'] = [folder_id]
    #         media = MediaFileUpload(file_path, resumable=True)
    #         file = service.files().create(body=file_metadata, media_body=media, fields='id', supportsAllDrives=True).execute()
    #         return file.get('id')
    #     except Exception as e:
    #         print(f"Error uploading file to Google Drive: {e}")
    #         return None
        
    @staticmethod
    async def upload_to_drive(credentials:Credentials, file:UploadFile, folder_id=None):
        try:
            await file.seek(0)
            service = build('drive', 'v3', credentials=credentials)
            file_metadata = {'name': file.filename}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            media = MediaIoBaseUpload(file.file, mimetype=file.content_type, resumable=True)
            file = service.files().create(body=file_metadata, media_body=media, fields='id', supportsAllDrives=True).execute()
            return file.get('id')
        except Exception as e:
            print(f"Error uploading file to Google Drive: {e}")
            return None