import csv
from io import StringIO

import pytest
from rest_framework.test import APIClient

from apps.tickets.models import Ticket

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("role", ["owner", "agent"])
def test_staff_can_list_all_organization_tickets(
    client: APIClient, scenario: dict, role: str
) -> None:
    client.force_login(scenario[f"acme_{role}"])
    response = client.get("/api/tickets/?organization=acme")
    assert response.status_code == 200
    assert [item["id"] for item in response.data["results"]] == [scenario["acme_ticket"].id]


def test_requester_only_sees_own_tickets(client: APIClient, scenario: dict) -> None:
    other = scenario["acme_agent"]
    Ticket.objects.create(
        organization=scenario["acme"],
        requester=other,
        subject="Not requester ticket",
        description="Hidden",
        first_response_due_at=scenario["acme_ticket"].first_response_due_at,
    )
    client.force_login(scenario["acme_requester"])
    response = client.get("/api/tickets/?organization=acme")
    assert response.status_code == 200
    assert [item["id"] for item in response.data["results"]] == [scenario["acme_ticket"].id]


@pytest.mark.parametrize("role", ["owner", "agent", "requester"])
def test_cross_organization_detail_is_not_found(
    client: APIClient, scenario: dict, role: str
) -> None:
    client.force_login(scenario[f"acme_{role}"])
    response = client.get(f"/api/tickets/{scenario['globex_ticket'].id}/")
    assert response.status_code == 404


def test_cross_organization_assignment_is_rejected(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_agent"])
    response = client.patch(
        f"/api/tickets/{scenario['acme_ticket'].id}/",
        {"assignee_id": scenario["globex_agent"].id},
        format="json",
    )
    assert response.status_code == 400
    scenario["acme_ticket"].refresh_from_db()
    assert scenario["acme_ticket"].assignee is None


def test_requester_cannot_update_ticket(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_requester"])
    response = client.patch(
        f"/api/tickets/{scenario['acme_ticket'].id}/",
        {"priority": "urgent"},
        format="json",
    )
    assert response.status_code == 400


def test_export_uses_same_visible_queryset(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_agent"])
    response = client.get("/api/tickets/export/?organization=acme")
    assert response.status_code == 200
    rows = list(csv.DictReader(StringIO(response.content.decode())))
    assert [int(row["id"]) for row in rows] == [scenario["acme_ticket"].id]
    assert "Globex ticket" not in response.content.decode()


def test_owner_only_membership_management(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_agent"])
    assert client.get("/api/organizations/acme/members/").status_code == 403
    client.force_login(scenario["acme_owner"])
    assert client.get("/api/organizations/acme/members/").status_code == 200


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", "/api/metrics/?organization=globex", None),
        ("get", "/api/tickets/export/?organization=globex", None),
        ("get", "/api/tickets/{ticket_id}/entries/", None),
        ("patch", "/api/tickets/{ticket_id}/", {"priority": "urgent"}),
        (
            "post",
            "/api/tickets/",
            {
                "organization_slug": "globex",
                "subject": "Cross-tenant attempt",
                "description": "Must not be created",
                "priority": "normal",
                "category": "Security",
            },
        ),
    ],
)
def test_cross_organization_endpoints_are_isolated(
    client: APIClient,
    scenario: dict,
    method: str,
    path: str,
    payload: dict | None,
) -> None:
    client.force_login(scenario["acme_requester"])
    url = path.format(ticket_id=scenario["globex_ticket"].id)
    response = getattr(client, method)(url, payload or {}, format="json")
    assert response.status_code == 404
