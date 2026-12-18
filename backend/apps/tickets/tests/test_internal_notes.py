import pytest
from rest_framework.test import APIClient

from apps.tickets.models import ConversationEntry

pytestmark = pytest.mark.django_db


def test_internal_notes_never_appear_in_requester_api(client: APIClient, scenario: dict) -> None:
    ticket = scenario["acme_ticket"]
    ConversationEntry.objects.create(
        ticket=ticket,
        author=scenario["acme_agent"],
        kind=ConversationEntry.Kind.INTERNAL_NOTE,
        body="Secret operational note",
    )
    ConversationEntry.objects.create(
        ticket=ticket,
        author=scenario["acme_agent"],
        kind=ConversationEntry.Kind.REPLY,
        body="Visible reply",
    )
    client.force_login(scenario["acme_requester"])
    response = client.get(f"/api/tickets/{ticket.id}/entries/")
    assert response.status_code == 200
    assert [entry["kind"] for entry in response.data] == ["reply"]
    assert b"Secret operational note" not in response.content


def test_requester_cannot_create_internal_note(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_requester"])
    response = client.post(
        f"/api/tickets/{scenario['acme_ticket'].id}/entries/",
        {"kind": "internal_note", "body": "Attempted secret"},
        format="json",
    )
    assert response.status_code == 400
    assert not ConversationEntry.objects.filter(body="Attempted secret").exists()


def test_requester_cannot_access_audit(client: APIClient, scenario: dict) -> None:
    client.force_login(scenario["acme_requester"])
    response = client.get(f"/api/tickets/{scenario['acme_ticket'].id}/audit/")
    assert response.status_code == 403
