from unittest.mock import Mock

from src.utils import email_service


def test_send_email_uses_ses_with_utf8_and_configured_sender(monkeypatch):
    ses_client = Mock()
    ses_client.send_email.return_value = {"MessageId": "ses-message-id"}
    client_factory = Mock(return_value=ses_client)
    monkeypatch.setattr(email_service.boto3, "client", client_factory)
    monkeypatch.setattr(email_service.settings, "EMAIL_FROM", "noreply@cowork.jdu.uz")
    monkeypatch.setattr(email_service.settings, "AWS_REGION", "ap-northeast-1")
    monkeypatch.setattr(email_service.settings, "AWS_ACCESS_KEY_ID", "")
    monkeypatch.setattr(email_service.settings, "AWS_SECRET_ACCESS_KEY", "")

    message_id = email_service.send_email(
        recipient="student@example.com",
        subject="テスト",
        text="メール本文",
    )

    assert message_id == "ses-message-id"
    client_factory.assert_called_once_with("ses", region_name="ap-northeast-1")
    ses_client.send_email.assert_called_once_with(
        Source="noreply@cowork.jdu.uz",
        Destination={"ToAddresses": ["student@example.com"]},
        Message={
            "Subject": {"Data": "テスト", "Charset": "UTF-8"},
            "Body": {"Text": {"Data": "メール本文", "Charset": "UTF-8"}},
        },
    )
