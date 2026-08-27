import uuid
from django.db import models
from apps.common.models import UUIDTimeStampedModel
from apps.collectors.models import Collector
from apps.devices.models import Device
from apps.catalog.models import MetricDefinition

class IngestionStatus(models.TextChoices):
    RECEIVED = "RECEIVED", "Received"
    PROCESSED = "PROCESSED", "Processed"
    REJECTED = "REJECTED", "Rejected"

class TelemetryIngestionBatch(UUIDTimeStampedModel):
    batch_id = models.UUIDField(default=uuid.uuid4, unique=True)
    collector = models.ForeignKey(Collector, on_delete=models.PROTECT, related_name="ingestion_batches")
    configuration_revision = models.PositiveBigIntegerField()
    source_created_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    poll_result_count = models.PositiveIntegerField(default=0)
    measurement_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=IngestionStatus.choices, default=IngestionStatus.RECEIVED)

class CollectorPollResult(UUIDTimeStampedModel):
    batch = models.ForeignKey(TelemetryIngestionBatch, on_delete=models.CASCADE, related_name="poll_results")
    collector = models.ForeignKey(Collector, on_delete=models.PROTECT)
    device = models.ForeignKey(Device, on_delete=models.PROTECT)
    poll_group = models.CharField(max_length=100, blank=True)
    protocol = models.CharField(max_length=30)
    status = models.CharField(max_length=30)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    requested_metric_count = models.PositiveIntegerField(default=0)
    successful_metric_count = models.PositiveIntegerField(default=0)
    failed_metric_count = models.PositiveIntegerField(default=0)
    error_category = models.CharField(max_length=50, blank=True)
    error_code = models.CharField(max_length=100, blank=True)
    error_message = models.CharField(max_length=1000, blank=True)

class TelemetryMeasurement(UUIDTimeStampedModel):
    batch = models.ForeignKey(TelemetryIngestionBatch, on_delete=models.PROTECT)
    poll_result = models.ForeignKey(CollectorPollResult, on_delete=models.CASCADE, related_name="measurements")
    collector = models.ForeignKey(Collector, on_delete=models.PROTECT)
    device = models.ForeignKey(Device, on_delete=models.PROTECT)
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    source_timestamp = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    quality = models.CharField(max_length=40)
    value_double = models.FloatField(null=True, blank=True)
    value_text = models.TextField(blank=True)
    error_category = models.CharField(max_length=50, blank=True)
    error_code = models.CharField(max_length=100, blank=True)
    error_message = models.CharField(max_length=1000, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["device", "metric", "source_timestamp"]),
            models.Index(fields=["collector", "source_timestamp"]),
        ]

class LatestTelemetry(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE)
    metric = models.ForeignKey(MetricDefinition, on_delete=models.CASCADE)
    collector = models.ForeignKey(Collector, on_delete=models.PROTECT)
    source_timestamp = models.DateTimeField()
    received_at = models.DateTimeField()
    quality = models.CharField(max_length=40)
    value_double = models.FloatField(null=True, blank=True)
    value_text = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["device", "metric"], name="uq_latest_device_metric")]
