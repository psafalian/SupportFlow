from typing import Any

from django.http import Http404
from rest_framework.exceptions import PermissionDenied

from .models import Membership, Organization

STAFF_ROLES = {Membership.Role.OWNER, Membership.Role.AGENT}


def membership_for(user: Any, organization: Organization) -> Membership:
    try:
        return Membership.objects.get(user=user, organization=organization)
    except Membership.DoesNotExist as exc:
        # Use 404 so callers cannot enumerate organizations by slug.
        raise Http404 from exc


def organization_for_member(user: Any, slug: str) -> tuple[Organization, Membership]:
    try:
        membership = Membership.objects.select_related("organization").get(
            user=user, organization__slug=slug
        )
    except Membership.DoesNotExist as exc:
        raise Http404 from exc
    return membership.organization, membership


def require_owner(user: Any, organization: Organization) -> Membership:
    membership = membership_for(user, organization)
    if membership.role != Membership.Role.OWNER:
        raise PermissionDenied("Only organization owners can manage memberships.")
    return membership
