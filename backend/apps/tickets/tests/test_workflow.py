from datetime import UTC, datetime, timedelta

import pytest
from rest_framework.exceptions import ValidationError

from apps.tickets.models import AuditEvent, Ticket
from apps.tickets.services import (
    first_response_deadline,
    is_first_response_overdue,
    update_ticket,
)

pytestmark = pytest.mark.django_db


def test_invalid_status_transition_is_atomic(scenario: dict) -> None:
    ticket = scenario["acme_ticket"]
    with pytest.raises(ValidationError):
        update_ticket(ticket=ticket, actor=scenario["acme_agent"], changes={"status": "resolved"})
    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.NEW
    assert not AuditEvent.objects.filter(ticket=ticket).exists()


def test_valid_status_transition_records_audit(scenario: dict) -> None:
    ticket = update_ticket(
        ticket=scenario["acme_ticket"],
        actor=scenario["acme_agent"],
        changes={"status": Ticket.Status.TRIAGED},
    )
    assert ticket.status == Ticket.Status.TRIAGED
    event = AuditEvent.objects.get(ticket=ticket)
    assert (event.from_value, event.to_value) == ("new", "triaged")


@pytest.mark.parametrize(
    ("priority", "hours"),
    [("urgent", 1), ("high", 4), ("normal", 12), ("low", 24)],
)
def test_calendar_time_deadline_boundaries(priority: str, hours: int) -> None:
    created = datetime(2026, 12, 18, 23, 30, tzinfo=UTC)
    assert first_response_deadline(priority, created) == created + timedelta(hours=hours)


def test_exact_deadline_is_not_overdue_but_next_microsecond_is(scenario: dict) -> None:
    ticket = scenario["acme_ticket"]
    due = ticket.first_response_due_at
    assert is_first_response_overdue(ticket, at=due) is False
    assert is_first_response_overdue(ticket, at=due + timedelta(microseconds=1)) is True
