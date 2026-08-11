# Defines the shared state for the AI Agent that connects CRM, ERP, and AI services.

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime


@dataclass
class SessionState:
    """Shared memory (state) that flows through all nodes in the LangGraph pipeline."""

    # User Info
    user: Dict[str, Any] = field(default_factory=lambda: {
        "id": None,
        "name": None,
        "email": None,
        "phone": None,
        "channel": "web",      # web / whatsapp / email / api
        "role": "customer",    # or "agent"
        "language": "en"
    })

    # Latest Message
    message: Dict[str, Any] = field(default_factory=lambda: {
        "text": "",
        "intent": None,
        "entities": {},
    })

  

    order_info: Dict[str, Any] = field(default_factory=lambda: {
    "order_id": None,
    "order_status": None,
    "delivery_location": None,
    "item": {
        "name": None,
        "size": None,
        "quantity": None,
    },
    "phone": None,
    "time_delivery": None,
    "cost_delivery": None,
    "order_price": None,
})

    product: Dict[str, Any] = field(default_factory=lambda: {
        "product_id": None,
        "product_name": None,
        "product_description": None,
        "category":None,
        "problem_solve":None,
        "price":None,
        "size":None,
        "currency": None,
        "quantity":None
    })

    delivery: Dict[str, Any] = field(default_factory=lambda: {
        "city_name": None,
        "price": None,
        "time": None,
    })


    # AI Processing
    nlu: Dict[str, Any] = field(default_factory=lambda: {
        "intent": None,
        "confidence": 0.0,
        "entities": {},
        "summary": None
    })

    # Context & Workflow Control
    context: Dict[str, Any] = field(default_factory=lambda: {
        "locale": "en",
        "handoff": False,
        "last_node": None,
        "session_id": None,
    })

    # Conversation History
    dialog: List[Dict[str, Any]] = field(default_factory=list)


    # Meta / Debug Info
    meta: Dict[str, Any] = field(default_factory=lambda: {
        "errors": [],
        "logs": []
    })

    # Helper: Convert to dict for saving or logging
    def to_dict(self) -> Dict[str, Any]:
        return {
            "user": self.user,
            "message": self.message,
            "order_info": self.order_info,
            "product": self.product,
            "nlu": self.nlu,
            "context": self.context,
            "dialog": self.dialog,
            "meta": self.meta
        }

    # Helper: Add a message to the dialog history
    def add_message(self, role: str, text: str):
        self.dialog.append({
            "role": role,
            "text": text,
        })
