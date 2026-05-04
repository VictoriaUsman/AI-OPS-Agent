import random
import string
from datetime import datetime, timedelta


def _generate_invoice_id() -> str:
    suffix = "".join(random.choices(string.digits, k=4))
    return f"INV-{suffix}"


def create_invoice(parameters: dict) -> dict:
    """Mock invoice generator."""
    client_name = parameters.get("client_name", "Unknown Client")
    amount = float(parameters.get("amount", 0))
    currency = parameters.get("currency", "USD")
    description = parameters.get("description", "Professional services")
    due_days = int(parameters.get("due_days", 30))

    invoice_id = _generate_invoice_id()
    issued_date = datetime.utcnow()
    due_date = issued_date + timedelta(days=due_days)

    return {
        "success": True,
        "invoice_id": invoice_id,
        "client_name": client_name,
        "amount": amount,
        "currency": currency,
        "description": description,
        "status": "issued",
        "issued_date": issued_date.strftime("%Y-%m-%d"),
        "due_date": due_date.strftime("%Y-%m-%d"),
        "pdf_url": f"https://invoices.internal/{invoice_id}.pdf",
        "message": f"Invoice {invoice_id} created for {client_name} — {currency} {amount:,.2f}",
    }
