"""Executor Agent — runs a single task by dispatching to the correct tool."""

from models.schemas import TaskItem, TaskResult
from tools import TOOL_REGISTRY
from datetime import datetime


def run_executor(task: TaskItem) -> TaskResult:
    """Execute one task and return a structured result."""
    tool_fn = TOOL_REGISTRY.get(task.tool.value)
    if tool_fn is None:
        return TaskResult(
            task_id=task.task_id,
            task_name=task.name,
            tool=task.tool.value,
            success=False,
            output={},
            error=f"Unknown tool: {task.tool.value}",
            executed_at=datetime.utcnow().isoformat(),
        )

    try:
        output = tool_fn(task.parameters)
        return TaskResult(
            task_id=task.task_id,
            task_name=task.name,
            tool=task.tool.value,
            success=output.get("success", True),
            output=output,
            executed_at=datetime.utcnow().isoformat(),
        )
    except Exception as exc:
        return TaskResult(
            task_id=task.task_id,
            task_name=task.name,
            tool=task.tool.value,
            success=False,
            output={},
            error=str(exc),
            executed_at=datetime.utcnow().isoformat(),
        )
