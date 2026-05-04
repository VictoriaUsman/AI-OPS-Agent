"""Task Planner Agent — breaks a natural-language ops request into ordered tasks."""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from models.schemas import PlannerOutput
from config import settings

_SYSTEM_PROMPT = """You are an expert operations planning agent inside an AI Ops system.

Your job: analyse the user's request and produce a precise, ordered list of tasks.

Available tools:
- create_invoice: generate and issue an invoice
  params: client_name, amount, currency (default USD), description, due_days (default 30)
- send_email: send an email to a recipient
  params: to, subject, body, from (default ops@company.com), attachments (list)
- schedule_meeting: create a calendar event and send invites
  params: title, attendees (list of emails), date (YYYY-MM-DD), time (HH:MM), duration_minutes, location, description
- log_to_database: write a record to an internal system
  params: entity_type, entity_id, action, data (dict), table
- send_slack_notification: post a message to a Slack channel
  params: channel (#name), message, username, blocks (list)

Rules:
1. Keep tasks minimal — only what is explicitly requested.
2. Order tasks logically (e.g. create_invoice before send_email with attachment).
3. Mark is_risky=true for: delete/purge actions, amounts > $10,000, bulk emails >100 recipients.
4. Set requires_approval=true if ANY task has is_risky=true.
5. Use realistic, complete parameters based on the request.
6. task_id must be unique (task_1, task_2, …).
"""


def run_planner(request: str, context: dict | None = None) -> PlannerOutput:
    """Call Claude to parse the request into a structured task plan."""
    llm = ChatAnthropic(
        model=settings.claude_model,
        api_key=settings.anthropic_api_key,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(PlannerOutput)

    context_block = ""
    if context:
        import json
        context_block = f"\n\nAdditional context:\n{json.dumps(context, indent=2)}"

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Plan this request:{context_block}\n\n{request}"),
    ]

    return structured_llm.invoke(messages)
