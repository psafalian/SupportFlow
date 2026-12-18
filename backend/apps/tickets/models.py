from django.conf import settings
from django.db import models

from apps.organizations.models import Organization


class Ticket(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class Status(models.TextChoices):
        NEW = "new", "New"
        TRIAGED = "triaged", "Triaged"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="tickets")
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requested_tickets"
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_tickets",
        null=True,
        blank=True,
    )
    subject = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=12, choices=Priority.choices, default=Priority.NORMAL)
    category = models.CharField(max_length=80, default="General")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    first_response_due_at = models.DateTimeField()
    first_responded_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [
            models.Index(
                fields=["organization", "status", "-updated_at"],
                name="ticket_org_status_updated_idx",
            ),
            models.Index(
                fields=["organization", "requester", "-created_at"], name="ticket_org_requester_idx"
            ),
            models.Index(
                fields=["organization", "assignee", "status"], name="ticket_org_assignee_idx"
            ),
            models.Index(
                fields=["organization", "first_response_due_at"], name="ticket_org_due_idx"
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(subject=""), name="ticket_subject_not_empty"
            ),
            models.CheckConstraint(
                condition=~models.Q(description=""), name="ticket_description_not_empty"
            ),
        ]

    def __str__(self) -> str:
        return f"#{self.pk} {self.subject}"


class ConversationEntry(models.Model):
    class Kind(models.TextChoices):
        REPLY = "reply", "Customer-visible reply"
        INTERNAL_NOTE = "internal_note", "Internal note"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="entries")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ticket_entries"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["ticket", "created_at"], name="entry_ticket_created_idx")]
        constraints = [
            models.CheckConstraint(condition=~models.Q(body=""), name="entry_body_not_empty")
        ]


class AuditEvent(models.Model):
    class Action(models.TextChoices):
        STATUS = "status", "Status changed"
        PRIORITY = "priority", "Priority changed"
        ASSIGNMENT = "assignment", "Assignment changed"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="audit_events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ticket_audit_events"
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    from_value = models.CharField(max_length=200, blank=True)
    to_value = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["ticket", "created_at"], name="audit_ticket_created_idx")]
