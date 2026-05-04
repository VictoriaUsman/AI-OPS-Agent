from datetime import datetime


def log_to_database(parameters: dict) -> dict:
    """Mock database logger — simulates writing a record to an external system."""
    entity_type = parameters.get("entity_type", "record")
    entity_id = parameters.get("entity_id", "unknown")
    action = parameters.get("action", "update")
    data = parameters.get("data", {})
    table = parameters.get("table", "general_log")

    return {
        "success": True,
        "table": table,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "action": action,
        "fields_updated": list(data.keys()),
        "logged_at": datetime.utcnow().isoformat(),
        "database_updated": True,
        "message": f"Logged {action} on {entity_type} '{entity_id}' to table '{table}'",
    }
