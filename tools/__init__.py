from tools.invoice import create_invoice
from tools.email_sender import send_email
from tools.calendar_scheduler import schedule_meeting
from tools.database_logger import log_to_database
from tools.slack_notifier import send_slack_notification

TOOL_REGISTRY: dict = {
    "create_invoice": create_invoice,
    "send_email": send_email,
    "schedule_meeting": schedule_meeting,
    "log_to_database": log_to_database,
    "send_slack_notification": send_slack_notification,
}

__all__ = [
    "TOOL_REGISTRY",
    "create_invoice",
    "send_email",
    "schedule_meeting",
    "log_to_database",
    "send_slack_notification",
]
