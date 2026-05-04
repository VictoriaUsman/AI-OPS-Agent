import random
import string
from datetime import datetime


def _message_id() -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=12))


def send_email(parameters: dict) -> dict:
    """Mock email sender."""
    to = parameters.get("to", "client@example.com")
    subject = parameters.get("subject", "No Subject")
    body = parameters.get("body", "")
    attachments = parameters.get("attachments", [])
    from_address = parameters.get("from", "ops@company.com")

    message_id = _message_id()

    return {
        "success": True,
        "message_id": message_id,
        "from": from_address,
        "to": to,
        "subject": subject,
        "sent_at": datetime.utcnow().isoformat(),
        "attachments_count": len(attachments),
        "email_sent": True,
        "message": f"Email sent to {to} — subject: '{subject}'",
    }
