"""Magazyn S3: AWS S3, HF Storage Bucket albo VersityGW. Połączenie opisują zmienne AWS_*."""

import io
import os
from functools import cache
from uuid import UUID

import boto3
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.config import Config
from botocore.exceptions import ClientError

BUCKET = os.environ.get("S3_BUCKET", "samples")


@cache
def s3():
    return boto3.client(
        "s3",
        config=Config(
            connect_timeout=5,
            read_timeout=30,
            retries={"total_max_attempts": 2},
            # HF nie obsługuje domyślnych sum kontrolnych ani bucketa w nazwie hosta
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def create_bucket() -> None:
    try:
        s3().head_bucket(Bucket=BUCKET)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        s3().create_bucket(Bucket=BUCKET)


def photo_key(sample_id: UUID) -> str:
    return f"photos/{sample_id}.jpg"


def pair_key(sample_id: UUID) -> str:
    return f"pairs/{sample_id}.parquet"


def store(photo: bytes, pair: dict) -> None:
    """Zapisuje parę: zdjęcie i jednowierszowy Parquet z tekstem."""
    sample_id = pair["sample_id"]
    row = {k: str(v) if isinstance(v, UUID) else v for k, v in pair.items()} | {
        "photo": photo_key(sample_id)
    }
    parquet = io.BytesIO()
    pq.write_table(pa.Table.from_pylist([row]), parquet)
    s3().put_object(Bucket=BUCKET, Key=photo_key(sample_id), Body=photo, ContentType="image/jpeg")
    s3().put_object(Bucket=BUCKET, Key=pair_key(sample_id), Body=parquet.getvalue())
