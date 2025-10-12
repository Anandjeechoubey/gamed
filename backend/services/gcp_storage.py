import os
import uuid
from typing import Optional
from google.cloud import storage
from google.oauth2 import service_account
from dotenv import load_dotenv

load_dotenv()


class GCPStorageService:
    """Service for uploading and managing assets in Google Cloud Storage"""
    
    def __init__(self):
        """Initialize GCP Storage client"""
        self.bucket_name = os.getenv("GCP_BUCKET_NAME")
        
        if not self.bucket_name:
            raise ValueError("GCP_BUCKET_NAME not found in environment variables")
        
        # Initialize the client
        # If GOOGLE_APPLICATION_CREDENTIALS is set, it will use that
        # Otherwise, it will try to use default credentials
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        
        if credentials_path and os.path.exists(credentials_path):
            credentials = service_account.Credentials.from_service_account_file(
                credentials_path
            )
            self.client = storage.Client(credentials=credentials)
        else:
            # Use default credentials (useful for GCP environments)
            self.client = storage.Client()
        
        self.bucket = self.client.bucket(self.bucket_name)
        print(f"GCP Storage initialized with bucket: {self.bucket_name}")
    
    async def upload_avatar(
        self, 
        image_bytes: bytes, 
        session_id: str, 
        character_id: str,
        content_type: str = "image/png"
    ) -> Optional[str]:
        """
        Upload a character avatar to GCP bucket
        
        Args:
            image_bytes: The image data as bytes
            session_id: Session ID for organizing files
            character_id: Character ID for unique naming
            content_type: MIME type of the image
            
        Returns:
            Public URL of the uploaded image or None if upload fails
        """
        try:
            # Create a unique filename
            filename = f"avatars/{session_id}/{character_id}_{uuid.uuid4().hex[:8]}.png"
            
            # Create blob and upload
            blob = self.bucket.blob(filename)
            blob.upload_from_string(image_bytes, content_type=content_type)
            
            # Make the blob publicly accessible
            blob.make_public()
            
            # Return the public URL
            public_url = blob.public_url
            print(f"Avatar uploaded successfully: {public_url}")
            return public_url
            
        except Exception as e:
            print(f"Error uploading avatar to GCP: {e}")
            return None
    
    async def upload_scene_background(
        self, 
        image_bytes: bytes, 
        session_id: str,
        content_type: str = "image/png"
    ) -> Optional[str]:
        """
        Upload a scene background to GCP bucket
        
        Args:
            image_bytes: The image data as bytes
            session_id: Session ID for organizing files
            content_type: MIME type of the image
            
        Returns:
            Public URL of the uploaded image or None if upload fails
        """
        try:
            # Create a unique filename
            filename = f"backgrounds/{session_id}/background_{uuid.uuid4().hex[:8]}.png"
            
            # Create blob and upload
            blob = self.bucket.blob(filename)
            blob.upload_from_string(image_bytes, content_type=content_type)
            
            # Make the blob publicly accessible
            blob.make_public()
            
            # Return the public URL
            public_url = blob.public_url
            print(f"Background uploaded successfully: {public_url}")
            return public_url
            
        except Exception as e:
            print(f"Error uploading background to GCP: {e}")
            return None
    
    async def delete_session_assets(self, session_id: str) -> bool:
        """
        Delete all assets for a session
        
        Args:
            session_id: Session ID to delete assets for
            
        Returns:
            True if deletion was successful
        """
        try:
            # Delete avatars
            avatar_blobs = list(self.bucket.list_blobs(prefix=f"avatars/{session_id}/"))
            for blob in avatar_blobs:
                blob.delete()
            
            # Delete backgrounds
            background_blobs = list(self.bucket.list_blobs(prefix=f"backgrounds/{session_id}/"))
            for blob in background_blobs:
                blob.delete()
            
            print(f"Deleted all assets for session {session_id}")
            return True
            
        except Exception as e:
            print(f"Error deleting session assets: {e}")
            return False


# Global storage service instance
storage_service = GCPStorageService()
