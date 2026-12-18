from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.organizations.models import Membership, Organization
from apps.organizations.permissions import STAFF_ROLES, membership_for

from .models import AuditEvent, ConversationEntry, Ticket

# SupportFlow intentionally uses simple 24/7 calendar time rather than business hours.
# Deadlines therefore include nights, weekends, and holidays.
FIRST_RESPONSE_TARGETS: dict[str, timedelta] = {
    Ticket.Priority.URGENT: timedelta(hours=1),
    Ticket.Priority.HIGH: timedelta(hours=4),
    Ticket.Priority.NORMAL: timedelta(hours=12),
    Ticket.Priority.LOW: timedelta(hours=24),
}

ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    Ticket.Status.NEW: {Ticket.Status.TRIAGED},
    Ticket.Status.TRIAGED: {Ticket.Status.IN_PROGRESS},
    Ticket.Status.IN_PROGRESS: {Ticket.Status.RESOLVED},
    Ticket.Status.RESOLVED: {Ticket.Status.IN_PROGRESS, Ticket.Status.CLOSED},
    Ticket.Status.CLOSED: set(),
}


def first_response_deadline(priority: str, created_at: datetime | None = None) -> datetime:
    try:
        target = FIRST_RESPONSE_TARGETS[priority]
    except KeyError as exc:
        raise ValidationError({"priority": ["Unknown priority."]}) from exc
    return (created_at or timezone.now()) + target


def is_first_response_overdue(ticket: Ticket, at: datetime | None = None) -> bool:
    if ticket.first_responded_at is not None:
        return False
    if ticket.status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}:
        return False
    return (at or timezone.now()) > ticket.first_response_due_at


@transaction.atomic
def create_ticket(
    *,
    organization: Organization,
    requester: User,
    subject: str,
    description: str,
    priority: str,
    category: str,
) -> Ticket:
    membership = membership_for(requester, organization)
    if membership.role != Membership.Role.REQUESTER:
        raise ValidationError({"organization_slug": ["Only requesters can open customer tickets."]})
    created_at = timezone.now()
    return Ticket.objects.create(
        organization=organization,
        requester=requester,
        subject=subject,
        description=description,
        priority=priority,
        category=category,
        first_response_due_at=first_response_deadline(priority, created_at),
        created_at=created_at,
    )


@transaction.atomic
def update_ticket(*, ticket: Ticket, actor: User, changes: Mapping[str, Any]) -> Ticket:
    # Do not join the nullable assignee while locking: PostgreSQL rejects FOR UPDATE
    # on the nullable side of an outer join. The later assignee access is one bounded query.
    locked = Ticket.objects.select_for_update().get(pk=ticket.pk)
    membership = membership_for(actor, locked.organization)
    if membership.role not in STAFF_ROLES:
        raise ValidationError({"detail": ["Only owners and agents can manage tickets."]})

    events: list[AuditEvent] = []
    update_fields: set[str] = {"updated_at"}

    if "status" in changes and changes["status"] != locked.status:
        new_status = str(changes["status"])
        if new_status not in ALLOWED_STATUS_TRANSITIONS.get(locked.status, set()):
            raise ValidationError(
                {"status": [f"Cannot transition from {locked.status} to {new_status}."]}
            )
        events.append(_event(locked, actor, AuditEvent.Action.STATUS, locked.status, new_status))
        locked.status = new_status
        if new_status == Ticket.Status.RESOLVED:
            locked.resolved_at = timezone.now()
            update_fields.add("resolved_at")
        elif new_status == Ticket.Status.IN_PROGRESS:
            locked.resolved_at = None
            update_fields.add("resolved_at")
        update_fields.add("status")

    if "priority" in changes and changes["priority"] != locked.priority:
        new_priority = str(changes["priority"])
        events.append(
            _event(locked, actor, AuditEvent.Action.PRIORITY, locked.priority, new_priority)
        )
        locked.priority = new_priority
        update_fields.add("priority")
        if locked.first_responded_at is None:
            locked.first_response_due_at = first_response_deadline(new_priority, locked.created_at)
            update_fields.add("first_response_due_at")

    if "assignee_id" in changes:
        assignee = _valid_assignee(locked.organization, changes["assignee_id"])
        if assignee != locked.assignee:
            old = locked.assignee.email if locked.assignee else ""
            new = assignee.email if assignee else ""
            events.append(_event(locked, actor, AuditEvent.Action.ASSIGNMENT, old, new))
            locked.assignee = assignee
            update_fields.add("assignee")

    for field in ("category", "subject", "description"):
        if field in changes and changes[field] != getattr(locked, field):
            setattr(locked, field, changes[field])
            update_fields.add(field)

    locked.save(update_fields=list(update_fields))
    AuditEvent.objects.bulk_create(events)
    return locked


@transaction.atomic
def add_entry(*, ticket: Ticket, actor: User, kind: str, body: str) -> ConversationEntry:
    locked = Ticket.objects.select_for_update().get(pk=ticket.pk)
    membership = membership_for(actor, locked.organization)
    if membership.role == Membership.Role.REQUESTER:
        if locked.requester_id != actor.pk:
            raise ValidationError({"detail": ["This ticket does not belong to you."]})
        if kind != ConversationEntry.Kind.REPLY:
            raise ValidationError({"kind": ["Requesters cannot create internal notes."]})
    elif membership.role not in STAFF_ROLES:
        raise ValidationError({"detail": ["You cannot comment on this ticket."]})

    entry = ConversationEntry.objects.create(ticket=locked, author=actor, kind=kind, body=body)
    if (
        membership.role in STAFF_ROLES
        and kind == ConversationEntry.Kind.REPLY
        and locked.first_responded_at is None
    ):
        locked.first_responded_at = entry.created_at
        locked.save(update_fields=["first_responded_at", "updated_at"])
    return entry


def _valid_assignee(organization: Organization, user_id: int | None) -> User | None:
    if user_id is None:
        return None
    try:
        membership = Membership.objects.select_related("user").get(
            organization=organization,
            user_id=user_id,
            role__in=STAFF_ROLES,
        )
    except Membership.DoesNotExist as exc:
        raise ValidationError(
            {"assignee_id": ["Assignee must be an owner or agent in this organization."]}
        ) from exc
    return membership.user


def _event(
    ticket: Ticket,
    actor: User,
    action: str,
    from_value: str,
    to_value: str,
) -> AuditEvent:
    return AuditEvent(
        ticket=ticket,
        actor=actor,
        action=action,
        from_value=from_value,
        to_value=to_value,
    )
