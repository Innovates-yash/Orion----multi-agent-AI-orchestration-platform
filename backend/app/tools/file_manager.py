"""MinIO file manager tool."""
import os
from typing import List

from app.tools.registry import BaseTool


class MinIOFileManager(BaseTool):
    """Tool for managing files in MinIO object storage."""
    
    name = "minio_file_manager"
    description = "Upload, download, and list files in MinIO storage"
    
    def __init__(self):
        """Initialize MinIO file manager."""
        self.endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")
        self.bucket = os.getenv("MINIO_BUCKET", "agentflow")
    
    async def upload(self, file_bytes: bytes, filename: str, run_id: str) -> str:
        """
        Upload a file to MinIO.
        
        Args:
            file_bytes: File content as bytes
            filename: Name of the file
            run_id: Run identifier for organizing files
            
        Returns:
            URL to the uploaded file
        """
        try:
            from miniopy_async import Minio
            
            client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=False
            )
            
            bucket_exists = await client.bucket_exists(self.bucket)
            if not bucket_exists:
                await client.make_bucket(self.bucket)
            
            object_name = f"{run_id}/{filename}"
            
            from io import BytesIO
            await client.put_object(
                self.bucket,
                object_name,
                BytesIO(file_bytes),
                len(file_bytes)
            )
            
            url = f"http://{self.endpoint}/{self.bucket}/{object_name}"
            print(f"[MinIO] Uploaded {filename} to {url}")
            
            return url
            
        except ImportError:
            print("[MinIO] miniopy-async not installed, returning mock URL")
            return f"mock://minio/{run_id}/{filename}"
            
        except Exception as e:
            print(f"[MinIO] Upload error: {e}")
            return f"error://upload-failed/{filename}"
    
    async def download(self, object_key: str) -> bytes:
        """
        Download a file from MinIO.
        
        Args:
            object_key: Object key in MinIO
            
        Returns:
            File content as bytes
        """
        try:
            from miniopy_async import Minio
            
            client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=False
            )
            
            response = await client.get_object(self.bucket, object_key)
            data = await response.read()
            
            print(f"[MinIO] Downloaded {object_key}, {len(data)} bytes")
            return data
            
        except ImportError:
            print("[MinIO] miniopy-async not installed, returning mock data")
            return b"Mock file content"
            
        except Exception as e:
            print(f"[MinIO] Download error: {e}")
            return b""
    
    async def list_files(self, run_id: str) -> List[str]:
        """
        List files for a specific run.
        
        Args:
            run_id: Run identifier
            
        Returns:
            List of file names
        """
        try:
            from miniopy_async import Minio
            
            client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=False
            )
            
            objects = await client.list_objects(
                self.bucket,
                prefix=f"{run_id}/",
                recursive=True
            )
            
            files = [obj.object_name for obj in objects]
            print(f"[MinIO] Listed {len(files)} files for run {run_id}")
            
            return files
            
        except ImportError:
            print("[MinIO] miniopy-async not installed, returning empty list")
            return []
            
        except Exception as e:
            print(f"[MinIO] List error: {e}")
            return []
