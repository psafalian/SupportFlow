import csv
from datetime import timedelta
from typing import Any, cast

from django.contrib.auth.models import User
from django.db.models import Avg, Count, ExpressionWrapper, F, Q, QuerySet, fields
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.organizations.models import Membership
from apps.organizations.permissions import STAFF_ROLES, organization_for_member

from .models import ConversationEntry, Ticket
from .serializers import (
    AuditEventSerializer,
    ConversationEntryCreateSerializer,
    ConversationEntrySerializer,
    TicketCreateSerializer,
    TicketSerializer,
    TicketUpdateSerializer,
)
from .services import add_entry


def visible_tickets(user: Any) -> QuerySet[Ticket]:
    memberships = Membership.objects.filter(user=user)
    staff_org_ids = memberships.filter(role__in=STAFF_ROLES).values("organization_id")
    requester_org_ids = memberships.filter(role=Membership.Role.REQUESTER).values("organization_id")
    return Ticket.objects.filter(
        Q(organization_id__in=staff_org_ids)
        | Q(organization_id__in=requester_org_ids, requester=user)
    ).distinct()


class TicketViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["subject", "description", "category", "requester__email"]
    ordering_fields = [
        "created_at",
        "updated_at",
        "priority",
        "status",
        "first_response_due_at",
    ]
    ordering = ["-updated_at"]

    def get_queryset(self) -> QuerySet[Ticket]:
        queryset = visible_tickets(self.request.user).select_related(
            "organization", "requester", "assignee"
        )
        params = self.request.query_params
        organization_slug = params.get("organization")
        if organization_slug:
            organization, _ = organization_for_member(self.request.user, organization_slug)
            queryset = queryset.filter(organization=organization)
        for field in ("status", "priority", "category"):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        assignee = params.get("assignee")
        if assignee == "unassigned":
            queryset = queryset.filter(assignee__isnull=True)
        elif assignee:
            try:
                queryset = queryset.filter(assignee_id=int(assignee))
            except ValueError:
                queryset = queryset.none()
        if params.get("overdue", "").lower() == "true":
            queryset = queryset.filter(
                first_responded_at__isnull=True,
                first_response_due_at__lt=timezone.now(),
            ).exclude(status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED])
        return queryset

    def get_serializer_class(self):  # type: ignore[no-untyped-def]
        if self.action == "create":
            return TicketCreateSerializer
        if self.action in {"partial_update", "update"}:
            return TicketUpdateSerializer
        return TicketSerializer

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save()
        return Response(
            TicketSerializer(ticket, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        ticket = self.get_object()
        serializer = self.get_serializer(ticket, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save()
        ticket = self.get_queryset().get(pk=ticket.pk)
        return Response(TicketSerializer(ticket, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["get", "post"], url_path="entries")
    def entries(self, request: Request, pk: str | None = None) -> Response:
        ticket = self.get_object()
        user = cast(User, request.user)
        membership = Membership.objects.get(user_id=user.pk, organization=ticket.organization)
        if request.method == "GET":
            entries = ticket.entries.select_related("author")
            if membership.role == Membership.Role.REQUESTER:
                entries = entries.filter(kind=ConversationEntry.Kind.REPLY)
            return Response(ConversationEntrySerializer(entries, many=True).data)

        serializer = ConversationEntryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = add_entry(ticket=ticket, actor=user, **serializer.validated_data)
        return Response(ConversationEntrySerializer(entry).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="audit")
    def audit(self, request: Request, pk: str | None = None) -> Response:
        ticket = self.get_object()
        user = cast(User, request.user)
        membership = Membership.objects.get(user_id=user.pk, organization=ticket.organization)
        if membership.role not in STAFF_ROLES:
            raise PermissionDenied("Audit history is available to owners and agents only.")
        events = ticket.audit_events.select_related("actor")
        return Response(AuditEventSerializer(events, many=True).data)

    @action(detail=False, methods=["get"], url_path="export")
    def export(self, request: Request) -> HttpResponse:
        queryset = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="supportflow-tickets.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "id",
                "organization",
                "subject",
                "status",
                "priority",
                "category",
                "requester",
                "assignee",
                "first_response_due_at_utc",
                "created_at_utc",
            ]
        )
        for ticket in queryset.iterator():
            writer.writerow(
                [
                    ticket.pk,
                    ticket.organization.slug,
                    ticket.subject,
                    ticket.status,
                    ticket.priority,
                    ticket.category,
                    ticket.requester.email,
                    ticket.assignee.email if ticket.assignee else "",
                    ticket.first_response_due_at.isoformat(),
                    ticket.created_at.isoformat(),
                ]
            )
        return response


class MetricsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        slug = request.query_params.get("organization")
        if not slug:
            return Response(
                {
                    "error": {
                        "status": 400,
                        "details": {"organization": ["This parameter is required."]},
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        organization, membership = organization_for_member(request.user, slug)
        tickets = Ticket.objects.filter(organization=organization)
        if membership.role == Membership.Role.REQUESTER:
            tickets = tickets.filter(requester_id=request.user.pk)

        open_statuses = [Ticket.Status.NEW, Ticket.Status.TRIAGED, Ticket.Status.IN_PROGRESS]
        now = timezone.now()
        aggregates = tickets.aggregate(
            total=Count("id"),
            open=Count("id", filter=Q(status__in=open_statuses)),
            resolved=Count(
                "id", filter=Q(status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED])
            ),
            overdue=Count(
                "id",
                filter=Q(
                    status__in=open_statuses,
                    first_responded_at__isnull=True,
                    first_response_due_at__lt=now,
                ),
            ),
            avg_first_response=Avg(
                ExpressionWrapper(
                    F("first_responded_at") - F("created_at"), output_field=fields.DurationField()
                ),
                filter=Q(first_responded_at__isnull=False),
            ),
            avg_resolution=Avg(
                ExpressionWrapper(
                    F("resolved_at") - F("created_at"), output_field=fields.DurationField()
                ),
                filter=Q(resolved_at__isnull=False),
            ),
        )
        return Response(
            {
                "total": aggregates["total"],
                "open": aggregates["open"],
                "resolved": aggregates["resolved"],
                "overdue": aggregates["overdue"],
                "average_first_response_seconds": _seconds(aggregates["avg_first_response"]),
                "average_resolution_seconds": _seconds(aggregates["avg_resolution"]),
            }
        )


def _seconds(value: timedelta | None) -> int | None:
    return round(value.total_seconds()) if value is not None else None
