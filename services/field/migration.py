"""Shadow comparison only. The legacy engine stays authoritative."""

import ast
import inspect
import json
from collections import Counter
from dataclasses import dataclass
from typing import Callable

from engagement import eligible
from intelligence.rules import contact_restriction, flags, unresolved_window
from simulation import seed


@dataclass(frozen=True)
class DecisionFacts:
    restriction: str
    status: str
    held: bool
    kind: str
    date_uncertain: bool
    risks: tuple[str, ...]
    escalated: bool

    @classmethod
    def from_ticket(cls, ticket):
        return cls(
            contact_restriction(ticket),
            ticket["status"],
            bool(ticket.get("hold")),
            ticket["kind"],
            unresolved_window(ticket),
            tuple(flags(ticket)),
            bool((ticket.get("ai") or {}).get("escalation_required")),
        )


def candidate(facts: DecisionFacts) -> str:
    if facts.restriction:
        return facts.restriction
    terminal = {"Completed", "Cancelled", "Escalated", "Closed", "Rejected"}
    if facts.held or facts.status in terminal:
        return "Closed or unresolved case"
    routine = {"Service information", "Pricing", "Booking", "Follow-up", "Rescheduling"}
    if facts.kind in routine and not any(
        [facts.date_uncertain, facts.risks, facts.escalated]
    ):
        return ""
    return "Manual review only"


def extract():
    """Extract ordered conditions directly from the checked-in legacy implementation."""
    fn = ast.parse(inspect.getsource(eligible)).body[0]
    lines = [
        "# Reminder eligibility rules for review",
        "",
        "Source: [engagement.eligible](../../services/engagement.py). First match wins.",
        "Review status: proposed. Production cutover is disabled.",
        "",
    ]
    descriptions = [
        "Respect a contact restriction first and return its specific reason.",
        "Exclude closed, rejected, cancelled, completed, escalated or held tickets.",
        "Require manual review for unresolved dates, risk flags, AI escalations or unsupported categories.",
    ]
    branches = [node for node in fn.body if isinstance(node, ast.If)]
    if len(branches) != len(descriptions) or ast.unparse(fn.body[-1]) != "return ''":
        raise ValueError("Legacy control flow changed. Review the specification.")
    for n, (desc, node) in enumerate(zip(descriptions, branches), 1):
        lines += [
            f"{n}. {desc}",
            f"   - Condition: {ast.unparse(node.test)}",
            f"   - Outcome: {ast.unparse(node.body[0])}",
        ]
    return "\n".join(
        lines
        + [
            "4. Otherwise, allow reminder preparation. Delivery still needs approval.",
            "",
        ]
    )


def replay(modern: Callable[[DecisionFacts], str] = candidate):
    differences, observed, ids = [], Counter(), set()
    for row in seed():
        expected = eligible(row)
        actual = modern(DecisionFacts.from_ticket(row))
        ids.add(row["email_id"])
        observed[expected or "eligible"] += 1
        if actual != expected:
            differences.append(
                {"ticket": row["email_id"], "legacy": expected, "candidate": actual}
            )
    if sum(observed.values()) != 500 or len(ids) != 500:
        raise ValueError("Expected 500 distinct records")
    return {
        "matched": 500 - len(differences),
        "cutover_blocked": bool(differences),
        "counts": dict(observed),
        "differences": differences,
    }


if __name__ == "__main__":
    print(extract())
    result = replay()
    print(json.dumps(result, indent=2))
    raise SystemExit(int(result["cutover_blocked"]))
