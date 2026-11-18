
import boto3


AWS_REGION = "eu-north-1"
AWS_PROFILE = "financial-market-data"


def create_s3_client():
    session = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    return session.client("s3")


if __name__ == "__main__":
    s3 = create_s3_client()

    response = s3.get_bucket_location(
        Bucket="financial-market-data-youssef-2026"
    )

    print("Successfully connected to S3!")
    print("Bucket location:", response["LocationConstraint"])
