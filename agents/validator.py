"""Validator Agent — uses Claude to verify a tool's output is sensible."""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from models.schemas import TaskItem, TaskResult, ValidatorOutput
from config import settings
import json

_SYSTEM_PROMPT = """You are a strict output validation agent for an AI Ops system.
Given a task definition and its execution result, determine if the result is valid and complete.

Validation criteria:
- success flag must be True
- Required output fields must be present (e.g. invoice_id for create_invoice)
- Amounts and IDs must be non-empty and sensible
- No error messages in the output

Be concise. Set confidence between 0.0 and 1.0.
"""


def run_validator(task: TaskItem, result: TaskResult) -> ValidatorOutput:
    """Ask Claude to validate the task result."""
    llm = ChatAnthropic(
        model=settings.claude_model,
        api_key=settings.anthropic_api_key,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(ValidatorOutput)

    payload = {
        "task": {
            "name": task.name,
            "tool": task.tool.value,
            "parameters": task.parameters,
        },
        "result": {
            "success": result.success,
            "output": result.output,
            "error": result.error,
        },
    }

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Validate this task result:\n{json.dumps(payload, indent=2)}"),
    ]

    return structured_llm.invoke(messages)
