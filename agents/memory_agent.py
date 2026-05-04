"""Memory Agent — persists session state and results to SQLite."""

import json
from datetime import datetime
from sqlalchemy.orm import Session as DBSession
from database.db import update_session, OpsTaskRecord
from models.schemas import TaskItem, TaskResult, SessionStatus


def persist_completed_session(
    db: DBSession,
    session_id: str,
    tasks: list[TaskItem],
    results: list[TaskResult],
    errors: list[str],
    final_output: dict,
) -> None:
    """Write final session data and individual task records to the database."""
    status = SessionStatus.FAILED if errors else SessionStatus.COMPLETED

    update_session(
        db,
        session_id,
        status=status.value,
        results=[r.model_dump() for r in results],
        final_output=final_output,
        errors=errors,
        completed_at=datetime.utcnow(),
    )

    # Write per-task records for auditability
    for task, result in zip(tasks, results):
        record = OpsTaskRecord(
            session_id=session_id,
            task_id=task.task_id,
            name=task.name,
            tool=task.tool.value,
            parameters=json.dumps(task.parameters),
            result=json.dumps(result.output),
            success=result.success,
            error=result.error,
            executed_at=datetime.fromisoformat(result.executed_at)
            if result.executed_at
            else None,
        )
        db.add(record)

    db.commit()


def build_final_output(
    tasks: list[TaskItem],
    results: list[TaskResult],
    errors: list[str],
) -> dict:
    """Produce the summary JSON returned to the caller."""
    task_names = [t.name for t in tasks]
    status = "failed" if errors else "completed"

    output: dict = {
        "tasks": task_names,
        "status": status,
        "requires_approval": False,
    }

    # Lift key fields from tool outputs for easy consumption
    for result in results:
        tool_out = result.output
        if "invoice_id" in tool_out:
            output["invoice_id"] = tool_out["invoice_id"]
        if "email_sent" in tool_out:
            output["email_sent"] = tool_out["email_sent"]
        if "database_updated" in tool_out:
            output["database_updated"] = tool_out["database_updated"]
        if "event_id" in tool_out:
            output["meeting_id"] = tool_out["event_id"]
        if "channel" in tool_out:
            output["slack_notified"] = True

    if errors:
        output["errors"] = errors

    return output
