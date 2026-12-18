from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MetricsView, TicketViewSet

router = DefaultRouter()
router.register("tickets", TicketViewSet, basename="ticket")

urlpatterns = [
    path("metrics/", MetricsView.as_view(), name="metrics"),
    path("", include(router.urls)),
]
