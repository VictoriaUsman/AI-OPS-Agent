import random
import string
from datetime import datetime


def _ts() -> str:
    return "".join(random.choices(string.digits, k=10)) + ".000100"


def send_slack_notification(parameters: dict) -> dict:
    """Mock Slack notifier."""
    channel = parameters.get("channel", "#general")
    message = parameters.get("message", "Notification from AI Ops Agent")
    username = parameters.get("username", "AI Ops Bot")
    blocks = parameters.get("blocks", [])

    ts = _ts()

    return {
        "success": True,
        "ok": True,
        "channel": channel,
        "ts": ts,
        "username": username,
        "message_preview": message[:80] + ("..." if len(message) > 80 else ""),
        "blocks_count": len(blocks),
        "sent_at": datetime.utcnow().isoformat(),
        "message": f"Slack notification sent to {channel}",
    }
