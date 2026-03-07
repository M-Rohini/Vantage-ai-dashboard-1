import traceback
import sys
from aws_utils import s3_client, S3_BUCKET_NAME, AWS_AVAILABLE

print(f"AWS_AVAILABLE: {AWS_AVAILABLE}")
print(f"Bucket: '{S3_BUCKET_NAME}'")

if not s3_client:
    print("s3_client is None!")
    sys.exit(1)

try:
    print("Attempting to list objects in bucket...")
    response = s3_client.list_objects_v2(Bucket=S3_BUCKET_NAME, MaxKeys=5)
    print("Success! Objects:")
    for obj in response.get('Contents', []):
        print(f" - {obj['Key']}")
except Exception as e:
    print("Error listing objects:")
    traceback.print_exc()

print("\nAttempting to upload a test file...")
try:
    s3_client.put_object(
        Bucket=S3_BUCKET_NAME,
        Key="reports/test_connection.txt",
        Body=b"test",
        ContentType="text/plain",
    )
    print("Success! File uploaded.")
except Exception as e:
    print("Error uploading file:")
    traceback.print_exc()
