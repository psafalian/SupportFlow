import pytest
from django.db import connection
from rest_framework.test import APIClient

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def test_ticket_list_runs_against_postgresql(client: APIClient, scenario: dict) -> None:
    assert connection.vendor == "postgresql"
    client.force_login(scenario["acme_agent"])
    response = client.get("/api/tickets/?organization=acme&ordering=first_response_due_at")
    assert response.status_code == 200
    assert response.data["count"] == 1
