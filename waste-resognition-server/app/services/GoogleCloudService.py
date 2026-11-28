from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

class GoogleCloudService:
    def __init__(self, client_id, client_secret, refresh_token, folder_id):
        self.folder_id = folder_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token

    def authenticate(self):
        credentials = Credentials(
            token=None,
            refresh_token=self.refresh_token,
            token_uri='https://oauth2.googleapis.com/token',
            client_id=self.client_id,
            client_secret=self.client_secret
        )

        return credentials

   