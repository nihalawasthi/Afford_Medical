from django.urls import path

from core import views

urlpatterns = [
    path("health", views.health, name="health"),
    path("vehicle-scheduling/run", views.vehicle_scheduling_run, name="vehicle-scheduling-run"),
    path("notifications/priority", views.priority_notifications, name="priority-notifications"),
]
