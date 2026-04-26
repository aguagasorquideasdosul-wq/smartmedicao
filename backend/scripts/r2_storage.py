import boto3
from botocore.client import Config
from backend.config import R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ACCOUNT_ID, R2_BUCKET_NAME

def upload_to_r2(file_path, object_key):
    """Upload arquivo para Cloudflare R2"""
    if not all([R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ACCOUNT_ID, R2_BUCKET_NAME]):
        raise ValueError("Configurações R2 não encontradas")

    s3_client = boto3.client(
        's3',
        endpoint_url=f'https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        config=Config(signature_version='s3v4')
    )

    # Upload do arquivo
    with open(file_path, 'rb') as file:
        s3_client.upload_fileobj(file, R2_BUCKET_NAME, object_key)

    # Retornar URL pública
    return f'https://{R2_BUCKET_NAME}.r2.cloudflarestorage.com/{object_key}'

def delete_from_r2(object_key):
    """Deletar arquivo do R2"""
    if not all([R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ACCOUNT_ID, R2_BUCKET_NAME]):
        raise ValueError("Configurações R2 não encontradas")

    s3_client = boto3.client(
        's3',
        endpoint_url=f'https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        config=Config(signature_version='s3v4')
    )

    s3_client.delete_object(Bucket=R2_BUCKET_NAME, Key=object_key)

def list_r2_objects(prefix=""):
    """Listar objetos no R2 com prefixo opcional"""
    if not all([R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ACCOUNT_ID, R2_BUCKET_NAME]):
        raise ValueError("Configurações R2 não encontradas")

    s3_client = boto3.client(
        's3',
        endpoint_url=f'https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        config=Config(signature_version='s3v4')
    )

    response = s3_client.list_objects_v2(Bucket=R2_BUCKET_NAME, Prefix=prefix)
    return response.get('Contents', [])