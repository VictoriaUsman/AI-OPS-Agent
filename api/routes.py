"""FastAPI route handlers for the AI Ops Agent."""

import json
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from database.db import (
    get_db,
    save_session,
    get_session,
    list_sessions,
    update_session,
)
from graph.ops_graph import run_ops_request
from models.schemas import (
    OpsRequest,
    ApprovalRequest,
    OpsResponse,
    SessionStatus,
    TaskItem,
    TaskResult,
    ToolType,
)

router = APIRouter(prefix="/api/v1/ops", tags=["ops"])


# ── Helpers ──────────────────────────────────────────────────────────────────

def _session_to_response(record) -> OpsResponse:
    tasks_raw = json.loads(record.planned_tasks) if record.planned_tasks else []
    tasks = [TaskItem(**{**t, "tool": ToolType(t["tool"])}) for t in tasks_raw]

    results_raw = json.loads(record.results) if record.results else []
    results = [TaskResult(**r) for r in results_raw]

    errors_raw = json.loads(record.errors) if record.errors else []
    final_output = json.loads(record.final_output) if record.final_output else None

    return OpsResponse(
        session_id=record.id,
        status=SessionStatus(record.status),
        tasks=tasks,
        results=results,
        requires_approval=record.requires_approval or False,
        approval_reason=record.approval_reason,
        final_output=final_output,
        errors=errors_raw,
        created_at=record.created_at.isoformat() if record.created_at else "",
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/request", response_model=OpsResponse, status_code=202)
def submit_request(payload: OpsRequest, db: DBSession = Depends(get_db)):
    """Submit a natural-language ops request to the agent."""
    session_id = str(uuid.uuid4())
    save_session(db, session_id, payload.request)

    state = run_ops_request(
        session_id=session_id,
        request=payload.request,
        context=payload.context,
        db_session=db,
    )

    record = get_session(db, session_id)
    if not record:
        raise HTTPException(status_code=500, detail="Session not found after execution")

    return _session_to_response(record)


@router.get("/status/{session_id}", response_model=OpsResponse)
def get_status(session_id: str, db: DBSession = Depends(get_db)):
    """Poll the status of a submitted request."""
    record = get_session(db, session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return _session_to_response(record)


@router.post("/approve/{session_id}", response_model=OpsResponse)
def approve_request(
    session_id: str,
    payload: ApprovalRequest,
    db: DBSession = Depends(get_db),
):
    """Approve or reject a pending-approval request."""
    record = get_session(db, session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")

    if record.status != SessionStatus.PENDING_APPROVAL.value:
        raise HTTPException(
            status_code=400,
            detail=f"Session is in status '{record.status}', not 'pending_approval'",
        )

    if not payload.approved:
        update_session(db, session_id, status="failed", errors=["Rejected by user"])
        return _session_to_response(get_session(db, session_id))

    # Load planned tasks and resume execution
    planned_tasks = json.loads(record.planned_tasks) if record.planned_tasks else []
    update_session(db, session_id, approved=True)

    state = run_ops_request(
        session_id=session_id,
        request=record.request,
        pre_planned_tasks=planned_tasks,
        approved=True,
        db_session=db,
    )

    return _session_to_response(get_session(db, session_id))


@router.get("/history", response_model=List[OpsResponse])
def get_history(limit: int = 20, db: DBSession = Depends(get_db)):
    """List recent ops sessions."""
    records = list_sessions(db, limit=limit)
    return [_session_to_response(r) for r in records]


@router.get("/history/{session_id}", response_model=OpsResponse)
def get_session_detail(session_id: str, db: DBSession = Depends(get_db)):
    """Get full detail for a specific session."""
    record = get_session(db, session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return _session_to_response(record)
