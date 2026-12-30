"""Przed startem usług: migracje oraz konta backendu i panelu z najmniejszymi uprawnieniami.

Tylko ten kontener i admin-account mają prawa administratora.
"""

import hashlib
import json
import os
from xml.sax.saxutils import escape

import boto3
import httpx
import psycopg
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from psycopg import sql
from psycopg.rows import dict_row

from . import storage
from .db import migrate

ROLES = {"backend": "BACKEND_SECRET", "admin": "ADMIN_SECRET"}


def prepare_database() -> None:
    with psycopg.connect(row_factory=dict_row) as c:
        migrate(c)
        for role, secret in ROLES.items():
            c.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(role), sql.Literal(os.environ[secret])
                )
            )


def gateway(path: str, body: str = "") -> int:
    """Wywołuje API administracyjne VersityGW."""
    url = os.environ["AWS_ENDPOINT_URL_S3"] + path
    request = AWSRequest(
        "PATCH",
        url,
        data=body,
        headers={"X-Amz-Content-Sha256": hashlib.sha256(body.encode()).hexdigest()},
    )
    session = boto3.Session()
    SigV4Auth(session.get_credentials(), "s3", session.region_name).add_auth(request)
    response = httpx.patch(url, content=body, headers=dict(request.headers))
    if response.status_code != 409:  # 409: konto już istnieje
        response.raise_for_status()
    return response.status_code


def prepare_storage() -> None:
    """Backend tylko dopisuje pliki, panel tylko czyta zdjęcia, nikt z nich nie usuwa."""
    for role, variable in ROLES.items():
        secret = f"<Secret>{escape(os.environ[variable])}</Secret>"
        if (
            gateway(
                "/create-user",
                f"<Account><Access>{role}</Access>{secret}<Role>user</Role></Account>",
            )
            == 409
        ):
            gateway(f"/update-user?access={role}", f"<MutableProps>{secret}</MutableProps>")
    storage.create_bucket()
    root = boto3.Session().get_credentials().access_key
    gateway(
        f"/change-bucket-owner?bucket={storage.BUCKET}&owner={root}"
    )  # do S008 właścicielem był backend
    allowed = [("backend", "s3:PutObject", "*"), ("admin", "s3:GetObject", "photos/*")]
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"AWS": role},
                "Action": action,
                "Resource": f"arn:aws:s3:::{storage.BUCKET}/{keys}",
            }
            for role, action, keys in allowed
        ],
    }
    storage.s3().put_bucket_policy(Bucket=storage.BUCKET, Policy=json.dumps(policy))


if __name__ == "__main__":
    prepare_database()
    prepare_storage()
