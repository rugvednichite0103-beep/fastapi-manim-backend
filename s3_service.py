"""
AWS S3 upload service for video files.
Uses pre-signed URLs for secure access.
"""
import os
from typing import Optional
from config import get_settings

settings = get_settings()


async def upload_to_s3(
    file_path: str,
    object_key: str,
    expiration: int = 3600  # URL expires in 1 hour by default
) -> Optional[str]:
    """
    Upload a file to S3 and return a pre-signed URL for access.
    
    Args:
        file_path: Local path to the file
        object_key: S3 object key (path in bucket)
        expiration: URL expiration time in seconds (default: 1 hour)
    
    Returns:
        Pre-signed URL for the uploaded file, or None on error
    """
    if not all([
        settings.aws_access_key_id,
        settings.aws_secret_access_key,
        settings.s3_bucket_name
    ]):
        print("S3 not configured, returning local path")
        return f"file://{file_path}"
    
    try:
        import boto3
        from botocore.exceptions import ClientError
        from botocore.config import Config
        
        # Create S3 client with signature version 4
        s3_client = boto3.client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
            config=Config(signature_version='s3v4')
        )
        
        # Upload file with proper content type
        s3_client.upload_file(
            file_path,
            settings.s3_bucket_name,
            object_key,
            ExtraArgs={
                "ContentType": "video/mp4",
                "ContentDisposition": "inline"  # Play in browser instead of download
            }
        )
        
        print(f"Uploaded to S3: {object_key}")
        
        # Generate pre-signed URL for access
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': settings.s3_bucket_name,
                'Key': object_key
            },
            ExpiresIn=expiration
        )
        
        print(f"Generated pre-signed URL (expires in {expiration}s)")
        return presigned_url
        
    except ImportError:
        print("boto3 not installed, returning local path")
        return f"file://{file_path}"
    except Exception as e:
        print(f"S3 upload error: {e}")
        return None


async def get_presigned_url(
    object_key: str,
    expiration: int = 3600
) -> Optional[str]:
    """
    Generate a new pre-signed URL for an existing S3 object.
    
    Args:
        object_key: S3 object key (path in bucket)
        expiration: URL expiration time in seconds (default: 1 hour)
    
    Returns:
        Pre-signed URL, or None on error
    """
    if not all([
        settings.aws_access_key_id,
        settings.aws_secret_access_key,
        settings.s3_bucket_name
    ]):
        return None
    
    try:
        import boto3
        from botocore.config import Config
        
        s3_client = boto3.client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
            config=Config(signature_version='s3v4')
        )
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': settings.s3_bucket_name,
                'Key': object_key
            },
            ExpiresIn=expiration
        )
        
        return presigned_url
        
    except Exception as e:
        print(f"Error generating pre-signed URL: {e}")
        return None
