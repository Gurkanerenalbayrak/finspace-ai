import asyncio
from functools import lru_cache
from typing import Any

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import settings


@lru_cache
def get_s3_client() -> Any:
    return boto3.client(
        "s3",
        endpoint_url=settings.minio_endpoint_url,
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
        config=Config(signature_version="s3v4"),
    )


def _ensure_bucket_sync() -> None:
    client = get_s3_client()
    try:
        client.head_bucket(Bucket=settings.minio_bucket)
    except ClientError:
        client.create_bucket(Bucket=settings.minio_bucket)


async def ensure_bucket() -> None:
    """Create the configured bucket if it doesn't exist yet. Call on startup."""
    await asyncio.to_thread(_ensure_bucket_sync)


def _upload_bytes_sync(key: str, data: bytes, content_type: str | None) -> None:
    extra_args = {"ContentType": content_type} if content_type else {}
    get_s3_client().put_object(Bucket=settings.minio_bucket, Key=key, Body=data, **extra_args)


async def upload_bytes(key: str, data: bytes, content_type: str | None = None) -> None:
    """Upload raw bytes to the configured bucket under `key`."""
    await asyncio.to_thread(_upload_bytes_sync, key, data, content_type)


def _download_bytes_sync(key: str) -> bytes:
    response = get_s3_client().get_object(Bucket=settings.minio_bucket, Key=key)
    return response["Body"].read()  # type: ignore[no-any-return]


async def download_bytes(key: str) -> bytes:
    """Download raw bytes for `key` from the configured bucket."""
    return await asyncio.to_thread(_download_bytes_sync, key)
