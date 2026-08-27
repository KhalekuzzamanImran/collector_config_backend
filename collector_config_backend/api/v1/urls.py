from django.urls import path
from .views import CollectorConfigView, CollectorHeartbeatView, CollectorTokenView, TelemetryBatchView

urlpatterns = [
    path("collector/auth/token/", CollectorTokenView.as_view(), name="collector-token"),
    path("collector/config/", CollectorConfigView.as_view(), name="collector-config"),
    path("collector/heartbeat/", CollectorHeartbeatView.as_view(), name="collector-heartbeat"),
    path("collector/telemetry/batches/", TelemetryBatchView.as_view(), name="collector-telemetry-batch"),
]
