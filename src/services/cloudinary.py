"""Cloudinary service for avatar uploads."""

import cloudinary
import cloudinary.uploader
from fastapi import UploadFile
import logging

from src.settings import settings

logger = logging.getLogger(__name__)


cloudinary.config(
    cloud_name=settings.cloudinary_cloud_name,
    api_key=settings.cloudinary_api_key,
    api_secret=settings.cloudinary_api_secret
)


async def upload_avatar(file: UploadFile, user_id: int) -> str:
    """
    Upload user avatar to Cloudinary.

    :param file: Uploaded file
    :param user_id: User ID for unique folder organization
    :return: Cloudinary URL of uploaded image
    :raises Exception: If upload fails
    """
    try:
        # Read file content
        file_content = await file.read()

        # Upload to Cloudinary
        result = cloudinary.uploader.upload(
            file_content,
            folder=f"contacthub/avatars",
            public_id=f"user_{user_id}",
            overwrite=True,
            transformation=[
                {"width": 250, "height": 250, "crop": "fill", "gravity": "face"},
                {"quality": "auto"},
                {"fetch_format": "auto"}
            ]
        )

        logger.info(f"Avatar uploaded for user {user_id}: {result['secure_url']}")
        return result["secure_url"]

    except Exception as e:
        logger.error(f"Failed to upload avatar for user {user_id}: {str(e)}")
        raise Exception(f"Avatar upload failed: {str(e)}")