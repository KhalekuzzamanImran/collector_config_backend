from rest_framework import serializers

from apps.collectors.models import CollectorStatus
from apps.devices.models import ProtocolType


POLL_STATUSES = ("SUCCESS", "PARTIAL_SUCCESS", "FAILED", "SKIPPED")
QUALITY_CODES = (
    "GOOD",
    "BAD",
    "MISSING",
    "STALE",
    "OUT_OF_RANGE",
    "COMMUNICATION_ERROR",
    "DECODE_ERROR",
    "ESTIMATED",
    "UNKNOWN",
)


class CollectorTokenRequestSerializer(serializers.Serializer):
    client_id = serializers.CharField(max_length=150)
    client_secret = serializers.CharField(max_length=500, trim_whitespace=False)


class ErrorSerializer(serializers.Serializer):
    category = serializers.CharField(max_length=50)
    code = serializers.CharField(max_length=100)
    message = serializers.CharField(max_length=1000)
    retryable = serializers.BooleanField(required=False, default=False)
    details = serializers.DictField(required=False, default=dict)


class MeasurementSerializer(serializers.Serializer):
    metric_id = serializers.CharField(max_length=120)
    value = serializers.JSONField(required=False, allow_null=True)
    quality = serializers.ChoiceField(choices=QUALITY_CODES)
    source_timestamp = serializers.DateTimeField()
    error = ErrorSerializer(required=False, allow_null=True)

    def validate(self, attrs):
        if attrs["quality"] == "GOOD" and attrs.get("value") is None:
            raise serializers.ValidationError("GOOD measurement requires a non-null value")
        return attrs


class PollResultSerializer(serializers.Serializer):
    device_id = serializers.CharField(max_length=120)
    poll_group = serializers.CharField(max_length=100, required=False, allow_blank=True)
    protocol = serializers.ChoiceField(choices=ProtocolType.values)
    status = serializers.ChoiceField(choices=POLL_STATUSES)
    started_at = serializers.DateTimeField(required=False, allow_null=True)
    completed_at = serializers.DateTimeField(required=False, allow_null=True)
    duration_ms = serializers.IntegerField(min_value=0, default=0)
    requested_metric_count = serializers.IntegerField(min_value=0, default=0)
    successful_metric_count = serializers.IntegerField(min_value=0, default=0)
    failed_metric_count = serializers.IntegerField(min_value=0, default=0)
    measurements = MeasurementSerializer(many=True, default=list)
    error = ErrorSerializer(required=False, allow_null=True)

    def validate(self, attrs):
        requested = attrs.get("requested_metric_count", 0)
        successful = attrs.get("successful_metric_count", 0)
        failed = attrs.get("failed_metric_count", 0)
        status = attrs["status"]

        if successful + failed > requested and requested != 0:
            raise serializers.ValidationError("successful + failed cannot exceed requested")
        if status == "SUCCESS" and failed:
            raise serializers.ValidationError("SUCCESS poll cannot contain failed metrics")
        if status == "PARTIAL_SUCCESS" and requested and (successful == 0 or failed == 0):
            raise serializers.ValidationError(
                "PARTIAL_SUCCESS requires both successful and failed metrics"
            )
        if status == "FAILED" and requested and successful == requested:
            raise serializers.ValidationError("FAILED poll cannot report all metrics successful")
        if attrs.get("started_at") and attrs.get("completed_at"):
            if attrs["completed_at"] < attrs["started_at"]:
                raise serializers.ValidationError("completed_at cannot be before started_at")
        return attrs


class TelemetryBatchSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()
    collector_id = serializers.CharField(max_length=100)
    configuration_revision = serializers.IntegerField(min_value=1)
    created_at = serializers.DateTimeField()
    poll_results = PollResultSerializer(many=True)


class HeartbeatSerializer(serializers.Serializer):
    collector_id = serializers.CharField(max_length=100)
    state = serializers.ChoiceField(choices=CollectorStatus.values)
    version = serializers.CharField(max_length=50, required=False, allow_blank=True)
    configuration_revision = serializers.IntegerField(min_value=1)
    uptime_seconds = serializers.IntegerField(min_value=0, default=0)
    configured_devices = serializers.IntegerField(min_value=0, default=0)
    online_devices = serializers.IntegerField(min_value=0, default=0)
    degraded_devices = serializers.IntegerField(min_value=0, default=0)
    offline_devices = serializers.IntegerField(min_value=0, default=0)
    pending_batches = serializers.IntegerField(min_value=0, default=0)
    scheduler_lag_seconds = serializers.FloatField(min_value=0, default=0)
    last_successful_upload_at = serializers.DateTimeField(required=False, allow_null=True)

    def validate(self, attrs):
        total_reported = (
            attrs["online_devices"] + attrs["degraded_devices"] + attrs["offline_devices"]
        )
        if total_reported > attrs["configured_devices"]:
            raise serializers.ValidationError(
                "online + degraded + offline cannot exceed configured_devices"
            )
        return attrs
