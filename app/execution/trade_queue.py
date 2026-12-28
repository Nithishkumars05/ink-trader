"""
Phase 9 - manual trading workflow.

Scanner -> Analysis -> Risk Evaluation -> Recommendation -> Human Decision
-> Broker

INK Trader never places an order automatically. Every scan cycle's
best opportunity becomes a PendingRecommendation; only an explicit
human "yes" (see app/utils/approval.py) turns it into an order.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PendingRecommendation:
    symbol: str
    signal: dict
    risk: dict
    reasons: list
    score: int
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "PENDING_APPROVAL"  # -> APPROVED / DECLINED / EXPIRED


class TradeQueue:
    """In-memory log of every recommendation this session has produced,
    for the dashboard's Trade Queue section and for auditability of
    what was suggested vs what a human actually approved."""

    def __init__(self, max_history=100):
        self.items = []
        self.max_history = max_history

    def add(self, recommendation):
        self.items.append(recommendation)
        self.items = self.items[-self.max_history:]
        return recommendation

    def pending(self):
        return [r for r in self.items if r.status == "PENDING_APPROVAL"]

    def history(self, limit=10):
        return self.items[-limit:]
