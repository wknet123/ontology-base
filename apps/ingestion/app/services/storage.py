"""MinIO object storage for raw uploaded documents: put/get/delete/presign."""
import io
from datetime import timedelta
from minio import Minio
from ..config import settings

_client = None


def client():
    global _client
    if _client is None:
        _client = Minio(settings.minio_endpoint, access_key=settings.minio_access_key, secret_key=settings.minio_secret_key, secure=settings.minio_secure)
        if not _client.bucket_exists(settings.minio_bucket):
            _client.make_bucket(settings.minio_bucket)
    return _client


def put_object(key: str, data: bytes, content_type: str = 'application/octet-stream') -> str:
    client().put_object(settings.minio_bucket, key, io.BytesIO(data), length=len(data), content_type=content_type)
    return f'{settings.minio_bucket}/{key}'


def get_object(key: str) -> bytes:
    resp = client().get_object(settings.minio_bucket, key)
    try:
        return resp.read()
    finally:
        resp.close(); resp.release_conn()


def delete_object(key: str) -> None:
    try:
        client().remove_object(settings.minio_bucket, key)
    except Exception:
        pass


def presign(key: str, expires: int = 3600) -> str:
    return client().presigned_get_object(settings.minio_bucket, key, expires=timedelta(seconds=expires))


def key_from_uri(uri: str) -> str:
    return uri.split('/', 1)[1] if uri and '/' in uri else uri


def doc_key(domain: str, source_id: str, doc_id: str, filename: str) -> str:
    return f'{domain or "unassigned"}/{source_id}/{doc_id}/{filename}'
