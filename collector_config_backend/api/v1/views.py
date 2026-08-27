from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import MetricDefinition
from apps.collectors.models import CollectorCredential, CollectorRuntimeState
from apps.devices.models import Device
from apps.telemetry.models import (
    CollectorPollResult,
    IngestionStatus,
    LatestTelemetry,
    TelemetryIngestionBatch,
    TelemetryMeasurement,
)
from .authentication import CollectorBearerAuthentication, issue_collector_token
from .config_builder import build_collector_config
from .permissions import IsCollector
from .serializers import (
    CollectorTokenRequestSerializer,
    HeartbeatSerializer,
    TelemetryBatchSerializer,
)


class CollectorTokenView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = CollectorTokenRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            credential = CollectorCredential.objects.select_related("collector").get(
                client_id=serializer.validated_data["client_id"],
                is_active=True,
                collector__is_active=True,
            )
        except CollectorCredential.DoesNotExist:
            return Response({"detail": "Invalid machine credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        if not credential.check_secret(serializer.validated_data["client_secret"]):
            return Response({"detail": "Invalid machine credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({
            "access_token": issue_collector_token(credential.collector),
            "token_type": "Bearer",
            "expires_in": 3600,
            "collector_id": credential.collector.code,
        })


class CollectorConfigView(APIView):
    authentication_classes = [CollectorBearerAuthentication]
    permission_classes = [IsCollector]

    def get(self, request):
        collector = request.user.collector
        etag = f'"collector-config-{collector.config_revision}"'
        if request.headers.get("If-None-Match") == etag:
            return Response(status=status.HTTP_304_NOT_MODIFIED, headers={"ETag": etag})
        payload = build_collector_config(collector)
        payload["generated_at"] = timezone.now()
        return Response(payload, headers={"ETag": etag})


class CollectorHeartbeatView(APIView):
    authentication_classes = [CollectorBearerAuthentication]
    permission_classes = [IsCollector]

    def post(self, request):
        serializer = HeartbeatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        collector = request.user.collector
        data = serializer.validated_data
        if data["collector_id"] != collector.code:
            return Response({"detail": "collector_id does not match authenticated collector"}, status=403)
        collector.status = data["state"]
        collector.software_version = data.get("version", "")
        collector.last_seen_at = timezone.now()
        collector.save(update_fields=["status", "software_version", "last_seen_at", "updated_at"])
        CollectorRuntimeState.objects.update_or_create(
            collector=collector,
            defaults={
                "configured_devices": data["configured_devices"],
                "online_devices": data["online_devices"],
                "degraded_devices": data["degraded_devices"],
                "offline_devices": data["offline_devices"],
                "pending_batches": data["pending_batches"],
                "configuration_revision": data["configuration_revision"],
                "scheduler_lag_seconds": data["scheduler_lag_seconds"],
                "uptime_seconds": data["uptime_seconds"],
                "last_successful_upload_at": data.get("last_successful_upload_at"),
            },
        )
        return Response({"accepted": True, "server_time": timezone.now()})


class TelemetryBatchView(APIView):
    authentication_classes = [CollectorBearerAuthentication]
    permission_classes = [IsCollector]

    @transaction.atomic
    def post(self, request):
        serializer = TelemetryBatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        collector = request.user.collector
        if data["collector_id"] != collector.code:
            return Response({"detail": "collector_id does not match authenticated collector"}, status=403)

        existing = TelemetryIngestionBatch.objects.filter(batch_id=data["batch_id"]).first()
        if existing:
            if existing.collector_id != collector.id:
                return Response({"detail": "batch_id already belongs to another collector"}, status=409)
            return Response({
                "batch_id": str(existing.batch_id),
                "accepted": True,
                "duplicate": True,
                "measurements_received": existing.measurement_count,
            })

        batch = TelemetryIngestionBatch.objects.create(
            batch_id=data["batch_id"],
            collector=collector,
            configuration_revision=data["configuration_revision"],
            source_created_at=data["created_at"],
            poll_result_count=len(data["poll_results"]),
        )
        measurement_count = 0

        for poll_data in data["poll_results"]:
            try:
                device = Device.objects.get(
                    collector=collector,
                    external_id=poll_data["device_id"],
                )
            except Device.DoesNotExist:
                transaction.set_rollback(True)
                return Response({"detail": f"Unknown device {poll_data['device_id']}"}, status=400)

            if poll_data["protocol"] != device.protocol:
                transaction.set_rollback(True)
                return Response(
                    {"detail": f"Protocol mismatch for device {device.external_id}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            top_error = poll_data.get("error") or {}
            poll = CollectorPollResult.objects.create(
                batch=batch,
                collector=collector,
                device=device,
                poll_group=poll_data.get("poll_group", ""),
                protocol=poll_data["protocol"],
                status=poll_data["status"],
                started_at=poll_data.get("started_at"),
                completed_at=poll_data.get("completed_at"),
                duration_ms=poll_data.get("duration_ms", 0),
                requested_metric_count=poll_data.get("requested_metric_count", 0),
                successful_metric_count=poll_data.get("successful_metric_count", 0),
                failed_metric_count=poll_data.get("failed_metric_count", 0),
                error_category=top_error.get("category", ""),
                error_code=top_error.get("code", ""),
                error_message=top_error.get("message", ""),
            )

            for item in poll_data["measurements"]:
                try:
                    metric = MetricDefinition.objects.get(key=item["metric_id"], is_active=True)
                except MetricDefinition.DoesNotExist:
                    transaction.set_rollback(True)
                    return Response({"detail": f"Unknown metric {item['metric_id']}"}, status=400)

                value = item.get("value")
                value_double = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
                value_text = "" if value is None or value_double is not None else str(value)
                error = item.get("error") or {}
                measurement = TelemetryMeasurement.objects.create(
                    batch=batch,
                    poll_result=poll,
                    collector=collector,
                    device=device,
                    metric=metric,
                    source_timestamp=item["source_timestamp"],
                    quality=item["quality"],
                    value_double=value_double,
                    value_text=value_text,
                    error_category=error.get("category", ""),
                    error_code=error.get("code", ""),
                    error_message=error.get("message", ""),
                )
                measurement_count += 1

                latest = LatestTelemetry.objects.filter(device=device, metric=metric).first()
                if latest is None or measurement.source_timestamp >= latest.source_timestamp:
                    LatestTelemetry.objects.update_or_create(
                        device=device,
                        metric=metric,
                        defaults={
                            "collector": collector,
                            "source_timestamp": measurement.source_timestamp,
                            "received_at": measurement.received_at,
                            "quality": measurement.quality,
                            "value_double": measurement.value_double,
                            "value_text": measurement.value_text,
                        },
                    )

        batch.measurement_count = measurement_count
        batch.status = IngestionStatus.PROCESSED
        batch.processed_at = timezone.now()
        batch.save(update_fields=["measurement_count", "status", "processed_at", "updated_at"])
        return Response({
            "batch_id": str(batch.batch_id),
            "accepted": True,
            "duplicate": False,
            "poll_results_received": batch.poll_result_count,
            "measurements_received": batch.measurement_count,
        }, status=status.HTTP_202_ACCEPTED)
