import boto3
from botocore.exceptions import ClientError
from botocore.config import Config
import os
from dotenv import load_dotenv

try:
    BUCKET_NAME: str = os.environ["BUCKET_NAME"]
    REGION: str =os.environ["REGION"]
except KeyError as e:
    raise RuntimeError(f"CRITICAL CONFIG ERROR: Missing key in .env: {e}")

def get_s3_client():
    return boto3.client(
        's3',
        region_name=REGION,
        config=Config(signature_version='s3v4')
    )

def generate_upload_url(object_key:str, expires_in:int=1800)->str|None:
    s3_client=get_s3_client()

    try:
        url= s3_client.generate_presigned_url(
            'put_object',
            Params={'Bucket': BUCKET_NAME, 'Key': object_key, 'ContentType': 'application/octet-stream'},
            ExpiresIn=expires_in
        )
        return url
    except ClientError:
        return None
    
def generate_download_url(object_key: str, expires_in:int=1800)-> str|None:
    s3_client=get_s3_client()

    try:
        url=s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET_NAME, 'Key': object_key},
            ExpiresIn=expires_in
        )
        return url
    except ClientError:
        return None
