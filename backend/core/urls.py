from django.urls import path

from . import views

urlpatterns = [
    # Health check
    path("", views.health_check, name="health_check"),
    # Ingestion
    path("ingestion/start/", views.start_ingestion, name="start_ingestion"),
    path("ingestion/stop/", views.stop_ingestion, name="stop_ingestion"),
    # Analytics
    path(
        "analytics/symbol/<str:symbol>/stats/",
        views.symbol_stats,
        name="symbol_stats",
    ),
    path(
        "analytics/symbol/<str:symbol>/series/",
        views.symbol_series,
        name="symbol_series",
    ),
    path("analytics/pair/", views.pair_analytics, name="pair_analytics"),
    path("analytics/export/", views.export_data, name="export_data"),
    # Alerts
    path("alerts/", views.alert_list, name="alert_list"),
    path("alerts/<int:alert_id>/", views.alert_detail, name="alert_detail"),
    path("alerts/evaluate/", views.evaluate_alerts, name="evaluate_alerts"),
    path("alerts/events/", views.alert_events, name="alert_events"),
]


