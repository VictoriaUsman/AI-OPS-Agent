"""Approval Agent — evaluates whether a task plan requires human sign-off."""

from models.schemas import TaskItem
from typing import tuple as Tuple


_HIGH_VALUE_THRESHOLD = 10_000.0
_RISKY_ACTIONS = {"delete", "purge", "remove", "clear", "bulk", "all"}


def evaluate_approval(tasks: list[TaskItem]) -> tuple[bool, str | None]:
    """
    Determine if the task list requires human approval.
    Returns (requires_approval, reason).
    """
    reasons = []

    for task in tasks:
        if task.is_risky:
            reasons.append(f"'{task.name}' is flagged as risky by the planner")

        # Check for large monetary amounts
        amount = task.parameters.get("amount")
        if amount is not None:
            try:
                if float(amount) > _HIGH_VALUE_THRESHOLD:
                    reasons.append(
                        f"'{task.name}' involves a large amount: ${float(amount):,.2f}"
                    )
            except (TypeError, ValueError):
                pass

        # Check description/name for destructive keywords
        combined = f"{task.name} {task.description}".lower()
        for keyword in _RISKY_ACTIONS:
            if keyword in combined:
                reasons.append(f"'{task.name}' contains risky keyword: '{keyword}'")
                break

    if reasons:
        return True, "; ".join(reasons)
    return False, None
