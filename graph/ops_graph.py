"""
LangGraph Orchestration — wires all agents into a stateful multi-step workflow.

Flow:
  START
    └─► planner_node    (Claude breaks request into tasks)
          │
          ├─► [needs approval] ──► END  (status=pending_approval)
          │
          └─► executor_node   (runs current task via tool)
                │
                └─► validator_node  (Claude checks output)
                      │
                      ├─► [more tasks] ──► executor_node  (loop)
                      │
                      └─► [all done]  ──► memory_node  (persist to DB)
                                               │
                                               └─► END
"""

from __future__ import annotations

import json
from typing import TypedDict, List, Optional, Annotated
import operator

from langgraph.graph import StateGraph, START, END

from agents.planner import run_planner
from agents.executor import run_executor
from agents.validator import run_validator
from agents.approval import evaluate_approval
from agents.memory_agent import persist_completed_session, build_final_output
from models.schemas import TaskItem, TaskResult, ToolType
from database.db import update_session


# ── Graph state ──────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    # Core inputs
    request: str
    session_id: str
    context: Optional[dict]

    # Planning
    tasks: List[dict]              # serialised TaskItem dicts
    requires_approval: bool
    approval_reason: Optional[str]
    approved: bool

    # Execution tracking
    current_task_idx: int
    results: Annotated[List[dict], operator.add]   # accumulated TaskResult dicts

    # Validation
    validation_issues: Annotated[List[str], operator.add]

    # Final
    errors: Annotated[List[str], operator.add]
    status: str                    # planning|pending_approval|executing|completed|failed
    final_output: Optional[dict]

    # DB session (passed as opaque handle; resolved in API layer)
    _db_session: Optional[object]


# ── Nodes ────────────────────────────────────────────────────────────────────

def planner_node(state: AgentState) -> dict:
    """Break the request into tasks. Skips re-planning if tasks already provided."""
    # Tasks already loaded (resume after approval)
    if state.get("tasks"):
        return {"status": "executing"}

    plan = run_planner(state["request"], state.get("context"))

    tasks_raw = [t.model_dump() for t in plan.tasks]
    # Convert enum to string for JSON-safe storage
    for t in tasks_raw:
        if hasattr(t.get("tool"), "value"):
            t["tool"] = t["tool"].value

    # Override planner's approval flag with our rule-based check
    task_objs = [
        TaskItem(**{**t, "tool": ToolType(t["tool"])}) for t in tasks_raw
    ]
    requires_approval, approval_reason = evaluate_approval(task_objs)

    new_status = "pending_approval" if requires_approval else "executing"

    db = state.get("_db_session")
    if db:
        update_session(
            db,
            state["session_id"],
            status=new_status,
            requires_approval=requires_approval,
            approval_reason=approval_reason,
            planned_tasks=tasks_raw,
        )

    return {
        "tasks": tasks_raw,
        "requires_approval": requires_approval,
        "approval_reason": approval_reason,
        "status": new_status,
    }


def executor_node(state: AgentState) -> dict:
    """Execute the current task in the list."""
    idx = state["current_task_idx"]
    task_raw = state["tasks"][idx]

    # Re-hydrate TaskItem
    task = TaskItem(**{**task_raw, "tool": ToolType(task_raw["tool"])})

    db = state.get("_db_session")
    if db:
        update_session(db, state["session_id"], status="executing")

    result: TaskResult = run_executor(task)
    return {
        "results": [result.model_dump()],
        "current_task_idx": idx + 1,
        "status": "executing",
    }


def validator_node(state: AgentState) -> dict:
    """Validate the most recently executed task result."""
    if not state["results"]:
        return {}

    last_result_raw = state["results"][-1]
    last_result = TaskResult(**last_result_raw)

    idx = state["current_task_idx"] - 1
    task_raw = state["tasks"][idx]
    task = TaskItem(**{**task_raw, "tool": ToolType(task_raw["tool"])})

    validation = run_validator(task, last_result)

    issues: list[str] = []
    if not validation.is_valid:
        issues = validation.issues or [f"Validation failed for '{task.name}'"]

    errors: list[str] = []
    if not last_result.success:
        errors = [last_result.error or f"Task '{task.name}' failed without error detail"]

    return {
        "validation_issues": issues,
        "errors": errors,
    }


def memory_node(state: AgentState) -> dict:
    """Persist results and build final output."""
    task_objs = [
        TaskItem(**{**t, "tool": ToolType(t["tool"])}) for t in state["tasks"]
    ]
    result_objs = [TaskResult(**r) for r in state["results"]]

    errors = state.get("errors", [])
    final_output = build_final_output(task_objs, result_objs, errors)

    db = state.get("_db_session")
    if db:
        persist_completed_session(
            db,
            state["session_id"],
            task_objs,
            result_objs,
            errors,
            final_output,
        )

    status = "failed" if errors else "completed"
    return {"final_output": final_output, "status": status}


# ── Routing ───────────────────────────────────────────────────────────────────

def route_after_planner(state: AgentState) -> str:
    if state.get("requires_approval") and not state.get("approved"):
        return "pending_approval"
    return "execute"


def route_after_validator(state: AgentState) -> str:
    # Stop on hard errors
    if state.get("errors"):
        return "finish"
    # Loop if more tasks remain
    if state["current_task_idx"] < len(state["tasks"]):
        return "continue"
    return "finish"


# ── Graph assembly ────────────────────────────────────────────────────────────

def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("validator", validator_node)
    workflow.add_node("memory", memory_node)

    workflow.add_edge(START, "planner")

    workflow.add_conditional_edges(
        "planner",
        route_after_planner,
        {"pending_approval": END, "execute": "executor"},
    )

    workflow.add_edge("executor", "validator")

    workflow.add_conditional_edges(
        "validator",
        route_after_validator,
        {"continue": "executor", "finish": "memory"},
    )

    workflow.add_edge("memory", END)

    return workflow.compile()


# Singleton graph instance
ops_graph = build_graph()


# ── Public API ────────────────────────────────────────────────────────────────

def run_ops_request(
    session_id: str,
    request: str,
    context: dict | None = None,
    pre_planned_tasks: list[dict] | None = None,
    approved: bool = False,
    db_session=None,
) -> AgentState:
    """
    Run the ops agent graph.

    Pass pre_planned_tasks + approved=True to resume after approval.
    """
    initial_state: AgentState = {
        "request": request,
        "session_id": session_id,
        "context": context or {},
        "tasks": pre_planned_tasks or [],
        "requires_approval": False,
        "approval_reason": None,
        "approved": approved,
        "current_task_idx": 0,
        "results": [],
        "validation_issues": [],
        "errors": [],
        "status": "planning",
        "final_output": None,
        "_db_session": db_session,
    }

    return ops_graph.invoke(initial_state)
