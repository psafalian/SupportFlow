from typing import Any, cast

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.models import User as DjangoUser
from django.db import transaction
from django.http import Http404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership, Organization
from .permissions import STAFF_ROLES, organization_for_member, require_owner
from .serializers import (
    MembershipCreateSerializer,
    MembershipSerializer,
    MembershipUpdateSerializer,
    OrganizationSerializer,
    UserSummarySerializer,
)

User = get_user_model()


class CsrfView(APIView):
    authentication_classes: list[type] = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request: Request) -> Response:
        return Response({"csrf": "cookie-set"})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes: list[type] = []
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        email = str(request.data.get("email", "")).strip().lower()
        password = str(request.data.get("password", ""))
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {
                    "error": {
                        "status": 400,
                        "details": {"non_field_errors": ["Invalid credentials."]},
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)
        return Response({"user": UserSummarySerializer(user).data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = cast(DjangoUser, request.user)
        memberships = list(
            Membership.objects.filter(user_id=user.pk).select_related("organization")
        )
        organizations = [membership.organization for membership in memberships]
        context = {"role_by_org": {m.organization_id: m.role for m in memberships}}
        return Response(
            {
                "user": UserSummarySerializer(request.user).data,
                "organizations": OrganizationSerializer(
                    organizations, many=True, context=context
                ).data,
            }
        )


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrganizationSerializer
    lookup_field = "slug"
    permission_classes = [IsAuthenticated]

    def get_queryset(self):  # type: ignore[no-untyped-def]
        user = cast(DjangoUser, self.request.user)
        return Organization.objects.filter(memberships__user_id=user.pk).distinct()

    def get_serializer_context(self) -> dict[str, Any]:
        context = super().get_serializer_context()
        user = cast(DjangoUser, self.request.user)
        context["role_by_org"] = dict(
            Membership.objects.filter(user_id=user.pk).values_list("organization_id", "role")
        )
        return context


class MembershipListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, slug: str) -> Response:
        organization, _ = organization_for_member(request.user, slug)
        require_owner(request.user, organization)
        memberships = Membership.objects.filter(organization=organization).select_related("user")
        return Response(MembershipSerializer(memberships, many=True).data)

    def post(self, request: Request, slug: str) -> Response:
        organization, _ = organization_for_member(request.user, slug)
        require_owner(request.user, organization)
        serializer = MembershipCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = User.objects.get(email__iexact=serializer.validated_data["email"])
        except User.DoesNotExist as exc:
            raise Http404("No existing user has that email address.") from exc
        membership, created = Membership.objects.get_or_create(
            organization=organization,
            user=user,
            defaults={"role": serializer.validated_data["role"]},
        )
        if not created:
            return Response(
                {"error": {"status": 400, "details": {"email": ["User is already a member."]}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(MembershipSerializer(membership).data, status=status.HTTP_201_CREATED)


class MembershipDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request: Request, slug: str, user_id: int) -> Response:
        organization, _ = organization_for_member(request.user, slug)
        require_owner(request.user, organization)
        serializer = MembershipUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = self._locked_membership(organization, user_id)
        new_role = serializer.validated_data["role"]
        self._ensure_owner_remains(organization, membership, new_role)
        membership.role = new_role
        membership.save(update_fields=["role"])
        return Response(MembershipSerializer(membership).data)

    @transaction.atomic
    def delete(self, request: Request, slug: str, user_id: int) -> Response:
        organization, _ = organization_for_member(request.user, slug)
        require_owner(request.user, organization)
        membership = self._locked_membership(organization, user_id)
        self._ensure_owner_remains(organization, membership, None)
        membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def _locked_membership(organization: Organization, user_id: int) -> Membership:
        try:
            return (
                Membership.objects.select_for_update()
                .select_related("user")
                .get(organization=organization, user_id=user_id)
            )
        except Membership.DoesNotExist as exc:
            raise Http404 from exc

    @staticmethod
    def _ensure_owner_remains(
        organization: Organization, membership: Membership, new_role: str | None
    ) -> None:
        if membership.role != Membership.Role.OWNER or new_role == Membership.Role.OWNER:
            return
        owner_count = (
            Membership.objects.select_for_update()
            .filter(organization=organization, role=Membership.Role.OWNER)
            .count()
        )
        if owner_count <= 1:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"role": ["An organization must keep at least one owner."]})


class AssigneeListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, slug: str) -> Response:
        organization, membership = organization_for_member(request.user, slug)
        if membership.role not in STAFF_ROLES:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Only owners and agents can view assignees.")
        staff = Membership.objects.filter(
            organization=organization, role__in=STAFF_ROLES
        ).select_related("user")
        return Response(UserSummarySerializer([item.user for item in staff], many=True).data)
