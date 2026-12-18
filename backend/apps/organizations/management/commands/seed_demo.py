from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.organizations.models import Membership, Organization
from apps.tickets.models import AuditEvent, ConversationEntry, Ticket
from apps.tickets.services import first_response_deadline

UserModel = get_user_model()

DEMO_PASSWORD = "SupportFlow!Demo1"

PEOPLE = {
    "acme": [
        ("acme.owner@example.com", "Avery", "Owner", Membership.Role.OWNER),
        ("acme.agent@example.com", "Jordan", "Agent", Membership.Role.AGENT),
        ("acme.requester@example.com", "Riley", "Requester", Membership.Role.REQUESTER),
    ],
    "globex": [
        ("globex.owner@example.com", "Morgan", "Owner", Membership.Role.OWNER),
        ("globex.agent@example.com", "Casey", "Agent", Membership.Role.AGENT),
        ("globex.requester@example.com", "Taylor", "Requester", Membership.Role.REQUESTER),
    ],
}


class Command(BaseCommand):
    help = "Create two isolated demo organizations, users, tickets, replies, notes, and audits."

    @transaction.atomic
    def handle(self, *args: object, **options: object) -> None:
        organizations = {
            "acme": self._organization("acme", "Acme Solar"),
            "globex": self._organization("globex", "Globex Logistics"),
        }
        users: dict[str, User] = {}
        for slug, people in PEOPLE.items():
            for email, first_name, last_name, role in people:
                user, _ = UserModel.objects.update_or_create(
                    email=email,
                    defaults={
                        "username": email,
                        "first_name": first_name,
                        "last_name": last_name,
                        "is_active": True,
                    },
                )
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
                Membership.objects.update_or_create(
                    organization=organizations[slug], user=user, defaults={"role": role}
                )
                users[email] = user

        self._ticket(
            organization=organizations["acme"],
            requester=users["acme.requester@example.com"],
            agent=users["acme.agent@example.com"],
            subject="Inverter dashboard stopped updating",
            description=(
                "The energy chart has not received a new reading since yesterday afternoon."
            ),
            priority=Ticket.Priority.HIGH,
            category="Monitoring",
            status=Ticket.Status.IN_PROGRESS,
            agent_reply="Thanks for the timestamps. We are checking the telemetry queue now.",
            note="Device logs show three delayed batches; ask platform team about queue pressure.",
        )
        self._ticket(
            organization=organizations["acme"],
            requester=users["acme.requester@example.com"],
            agent=users["acme.agent@example.com"],
            subject="Add a second billing contact",
            description="Please copy invoices to our finance operations address.",
            priority=Ticket.Priority.LOW,
            category="Billing",
            status=Ticket.Status.NEW,
        )
        overdue = self._ticket(
            organization=organizations["acme"],
            requester=users["acme.requester@example.com"],
            agent=users["acme.agent@example.com"],
            subject="Production API returns intermittent 503s",
            description="Roughly one in five requests fails from both of our regions.",
            priority=Ticket.Priority.URGENT,
            category="API",
            status=Ticket.Status.TRIAGED,
        )
        Ticket.objects.filter(pk=overdue.pk).update(
            created_at=timezone.now() - timedelta(hours=3),
            first_response_due_at=timezone.now() - timedelta(hours=2),
        )
        self._ticket(
            organization=organizations["globex"],
            requester=users["globex.requester@example.com"],
            agent=users["globex.agent@example.com"],
            subject="Shipment webhook signature mismatch",
            description="Signatures started failing after rotating our receiving endpoint.",
            priority=Ticket.Priority.NORMAL,
            category="Integrations",
            status=Ticket.Status.NEW,
        )
        self.stdout.write(self.style.SUCCESS("SupportFlow demo data is ready."))

    @staticmethod
    def _organization(slug: str, name: str) -> Organization:
        organization, _ = Organization.objects.update_or_create(slug=slug, defaults={"name": name})
        return organization

    @staticmethod
    def _ticket(
        *,
        organization: Organization,
        requester: User,
        agent: User,
        subject: str,
        description: str,
        priority: str,
        category: str,
        status: str,
        agent_reply: str | None = None,
        note: str | None = None,
    ) -> Ticket:
        ticket, created = Ticket.objects.get_or_create(
            organization=organization,
            requester=requester,
            subject=subject,
            defaults={
                "description": description,
                "priority": priority,
                "category": category,
                "status": status,
                "assignee": agent if status != Ticket.Status.NEW else None,
                "first_response_due_at": first_response_deadline(priority),
            },
        )
        if not created:
            return ticket
        if status != Ticket.Status.NEW:
            AuditEvent.objects.create(
                ticket=ticket,
                actor=agent,
                action=AuditEvent.Action.ASSIGNMENT,
                from_value="",
                to_value=agent.email,
            )
        if agent_reply:
            entry = ConversationEntry.objects.create(
                ticket=ticket,
                author=agent,
                kind=ConversationEntry.Kind.REPLY,
                body=agent_reply,
            )
            ticket.first_responded_at = entry.created_at
            ticket.save(update_fields=["first_responded_at"])
        if note:
            ConversationEntry.objects.create(
                ticket=ticket,
                author=agent,
                kind=ConversationEntry.Kind.INTERNAL_NOTE,
                body=note,
            )
        return ticket
