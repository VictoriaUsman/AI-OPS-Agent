from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ToolType(str, Enum):
    CREATE_INVOICE = "create_invoice"
    SEND_EMAIL = "send_email"
    SCHEDULE_MEETING = "schedule_meeting"
    LOG_TO_DATABASE = "log_to_database"
    SEND_SLACK_NOTIFICATION = "send_slack_notification"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class SessionStatus(str, Enum):
    PLANNING = "planning"
    PENDING_APPROVAL = "pending_approval"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskItem(BaseModel):
    task_id: str
    name: str
    description: str
    tool: ToolType
    parameters: Dict[str, Any]
    is_risky: bool = False
    status: TaskStatus = TaskStatus.PENDING


class TaskResult(BaseModel):
    task_id: str
    task_name: str
    tool: str
    success: bool
    output: Dict[str, Any]
    error: Optional[str] = None
    executed_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# ── Planner output schema (structured LLM output) ──────────────────────────

class PlannerTaskItem(BaseModel):
    task_id: str = Field(description="Unique short ID like 'task_1'")
    name: str = Field(description="Short task name")
    description: str = Field(description="What this task does")
    tool: ToolType = Field(description="Which tool to use")
    parameters: Dict[str, Any] = Field(description="Tool parameters")
    is_risky: bool = Field(
        default=False,
        description="True for irreversible actions: deletes, large amounts >$10k, bulk sends",
    )


class PlannerOutput(BaseModel):
    tasks: List[PlannerTaskItem]
    reasoning: str = Field(description="Why you chose these tasks and order")
    requires_approval: bool = Field(
        description="True if any task is_risky or involves large sums"
    )
    approval_reason: Optional[str] = Field(
        default=None, description="Explain why approval is needed"
    )


# ── Validator output schema ─────────────────────────────────────────────────

class ValidatorOutput(BaseModel):
    is_valid: bool
    confidence: float = Field(ge=0.0, le=1.0)
    issues: List[str] = Field(default_factory=list)
    recommendation: str


# ── API request / response models ──────────────────────────────────────────

class OpsRequest(BaseModel):
    request: str = Field(
        description="Natural language ops request",
        examples=["Create an invoice for Acme Corp for $2,500, send it, and log it in the system."],
    )
    context: Optional[Dict[str, Any]] = None


class ApprovalRequest(BaseModel):
    approved: bool
    reason: Optional[str] = None


class OpsResponse(BaseModel):
    session_id: str
    status: SessionStatus
    tasks: List[TaskItem] = []
    results: List[TaskResult] = []
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    final_output: Optional[Dict[str, Any]] = None
    errors: List[str] = []
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
