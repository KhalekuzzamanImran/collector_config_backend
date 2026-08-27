from django.db import models
from apps.common.models import UUIDTimeStampedModel
from apps.devices.models import Device
from apps.catalog.models import MetricDefinition

class PollGroup(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="poll_groups")
    key = models.CharField(max_length=100)
    interval_seconds = models.PositiveIntegerField()
    timeout_ms = models.PositiveIntegerField(null=True, blank=True)
    retry_count = models.PositiveSmallIntegerField(null=True, blank=True)
    priority = models.PositiveSmallIntegerField(default=50)
    jitter_seconds = models.PositiveIntegerField(default=0)
    enabled = models.BooleanField(default=True)
    metrics = models.ManyToManyField(MetricDefinition, through="PollGroupMetric")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["device", "key"], name="uq_poll_group_device_key")]

class PollGroupMetric(UUIDTimeStampedModel):
    poll_group = models.ForeignKey(PollGroup, on_delete=models.CASCADE)
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    enabled = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["poll_group", "metric"], name="uq_pollgroup_metric")]

class ConfigurationRevision(UUIDTimeStampedModel):
    collector = models.ForeignKey("collectors.Collector", on_delete=models.CASCADE, related_name="revisions")
    revision = models.PositiveBigIntegerField()
    summary = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["collector", "revision"], name="uq_collector_revision")]
