from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AssigneeListView,
    CsrfView,
    LoginView,
    LogoutView,
    MembershipDetailView,
    MembershipListCreateView,
    MeView,
    OrganizationViewSet,
)

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")

urlpatterns = [
    path("auth/csrf/", CsrfView.as_view(), name="csrf"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path(
        "organizations/<slug:slug>/assignees/",
        AssigneeListView.as_view(),
        name="assignee-list",
    ),
    path(
        "organizations/<slug:slug>/members/",
        MembershipListCreateView.as_view(),
        name="membership-list",
    ),
    path(
        "organizations/<slug:slug>/members/<int:user_id>/",
        MembershipDetailView.as_view(),
        name="membership-detail",
    ),
    path("", include(router.urls)),
]
