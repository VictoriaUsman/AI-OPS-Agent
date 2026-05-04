import random
import string
from datetime import datetime


def _event_id() -> str:
    return "EVT-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def schedule_meeting(parameters: dict) -> dict:
    """Mock calendar scheduler."""
    title = parameters.get("title", "Meeting")
    attendees = parameters.get("attendees", [])
    date = parameters.get("date", "2026-05-10")
    time = parameters.get("time", "10:00")
    duration_minutes = int(parameters.get("duration_minutes", 60))
    location = parameters.get("location", "Google Meet")
    description = parameters.get("description", "")

    event_id = _event_id()

    return {
        "success": True,
        "event_id": event_id,
        "title": title,
        "attendees": attendees,
        "date": date,
        "time": time,
        "duration_minutes": duration_minutes,
        "location": location,
        "calendar_link": f"https://calendar.internal/event/{event_id}",
        "invites_sent": len(attendees),
        "created_at": datetime.utcnow().isoformat(),
        "message": f"Meeting '{title}' scheduled for {date} at {time} ({duration_minutes} min)",
    }
