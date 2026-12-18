from typing import Any

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.organizations.models import Membership, Organization
from apps.tickets.models import Ticket
from apps.tickets.services import first_response_deadline

User = get_user_model()


@pytest.fixture
def scenario(db: Any) -> dict[str, Any]:
    acme = Organization.objects.create(name="Acme", slug="acme")
    globex = Organization.objects.create(name="Globex", slug="globex")
    result: dict[str, Any] = {"acme": acme, "globex": globex}
    for organization, prefix in ((acme, "acme"), (globex, "globex")):
        for role in (Membership.Role.OWNER, Membership.Role.AGENT, Membership.Role.REQUESTER):
            user = User.objects.create_user(
                username=f"{prefix}.{role}@example.com",
                email=f"{prefix}.{role}@example.com",
                password="test-password",
            )
            Membership.objects.create(organization=organization, user=user, role=role)
            result[f"{prefix}_{role}"] = user
    result["acme_ticket"] = Ticket.objects.create(
        organization=acme,
        requester=result["acme_requester"],
        subject="Acme ticket",
        description="Acme only",
        priority=Ticket.Priority.NORMAL,
        category="General",
        first_response_due_at=first_response_deadline(Ticket.Priority.NORMAL),
    )
    result["globex_ticket"] = Ticket.objects.create(
        organization=globex,
        requester=result["globex_requester"],
        subject="Globex ticket",
        description="Globex only",
        priority=Ticket.Priority.HIGH,
        category="General",
        first_response_due_at=first_response_deadline(Ticket.Priority.HIGH),
    )
    return result


@pytest.fixture
def client() -> APIClient:
    return APIClient()
