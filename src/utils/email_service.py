import logging

import boto3
# pyrefly: ignore [missing-import]
from botocore.exceptions import BotoCoreError, ClientError

from src.config import settings

logger = logging.getLogger(__name__)


def send_email(recipient: str, subject: str, text: str) -> str:
    client_options = {"region_name": settings.AWS_REGION}
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        client_options["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        client_options["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY

    client = boto3.client("ses", **client_options)
    try:
        response = client.send_email(
            Source=settings.EMAIL_FROM,
            Destination={"ToAddresses": [recipient]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {"Text": {"Data": text, "Charset": "UTF-8"}},
            },
        )
    except (BotoCoreError, ClientError):
        logger.exception("SES email delivery failed")
        raise

    message_id = response["MessageId"]
    logger.info("SES email sent; message_id=%s", message_id)
    return message_id
