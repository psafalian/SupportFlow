from rest_framework import serializers

from apps.organizations.permissions import organization_for_member
from apps.organizations.serializers import UserSummarySerializer

from .models import AuditEvent, ConversationEntry, Ticket
from .services import create_ticket, is_first_response_overdue, update_ticket


class TicketSerializer(serializers.ModelSerializer):
    organization = serializers.SerializerMethodField()
    requester = UserSummarySerializer(read_only=True)
    assignee = UserSummarySerializer(read_only=True)
    is_overdue = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "organization",
            "requester",
            "assignee",
            "subject",
            "description",
            "priority",
            "category",
            "status",
            "first_response_due_at",
            "first_responded_at",
            "resolved_at",
            "is_overdue",
            "created_at",
            "updated_at",
        ]

    def get_organization(self, obj: Ticket) -> dict[str, str]:
        return {"slug": obj.organization.slug, "name": obj.organization.name}

    def get_is_overdue(self, obj: Ticket) -> bool:
        return is_first_response_overdue(obj)


class TicketCreateSerializer(serializers.Serializer):
    organization_slug = serializers.SlugField(write_only=True)
    subject = serializers.CharField(max_length=200, trim_whitespace=True)
    description = serializers.CharField(trim_whitespace=True)
    priority = serializers.ChoiceField(
        choices=Ticket.Priority.choices, default=Ticket.Priority.NORMAL
    )
    category = serializers.CharField(max_length=80, trim_whitespace=True, default="General")

    def create(self, validated_data: dict) -> Ticket:
        request = self.context["request"]
        organization, _ = organization_for_member(
            request.user, validated_data.pop("organization_slug")
        )
        return create_ticket(organization=organization, requester=request.user, **validated_data)


class TicketUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices, required=False)
    priority = serializers.ChoiceField(choices=Ticket.Priority.choices, required=False)
    assignee_id = serializers.IntegerField(required=False, allow_null=True)
    subject = serializers.CharField(max_length=200, required=False, trim_whitespace=True)
    description = serializers.CharField(required=False, trim_whitespace=True)
    category = serializers.CharField(max_length=80, required=False, trim_whitespace=True)

    def update(self, instance: Ticket, validated_data: dict) -> Ticket:
        return update_ticket(
            ticket=instance, actor=self.context["request"].user, changes=validated_data
        )


class ConversationEntrySerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)

    class Meta:
        model = ConversationEntry
        fields = ["id", "author", "kind", "body", "created_at"]


class ConversationEntryCreateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=ConversationEntry.Kind.choices)
    body = serializers.CharField(trim_whitespace=True)


class AuditEventSerializer(serializers.ModelSerializer):
    actor = UserSummarySerializer(read_only=True)

    class Meta:
        model = AuditEvent
        fields = ["id", "actor", "action", "from_value", "to_value", "created_at"]
