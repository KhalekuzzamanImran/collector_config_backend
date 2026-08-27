from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from apps.common.models import UUIDTimeStampedModel

class CollectorStatus(models.TextChoices):
    UNKNOWN = "UNKNOWN", "Unknown"
    STARTING = "STARTING", "Starting"
    READY = "READY", "Ready"
    DEGRADED = "DEGRADED", "Degraded"
    FAILED = "FAILED", "Failed"
    OFFLINE = "OFFLINE", "Offline"

class Collector(UUIDTimeStampedModel):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200)
    organization_code = models.CharField(max_length=100)
    site_code = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=CollectorStatus.choices, default=CollectorStatus.UNKNOWN)
    config_revision = models.PositiveBigIntegerField(default=1)
    software_version = models.CharField(max_length=50, blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.code} - {self.name}"

class CollectorCredential(UUIDTimeStampedModel):
    collector = models.OneToOneField(Collector, on_delete=models.CASCADE, related_name="credential")
    client_id = models.CharField(max_length=150, unique=True)
    secret_hash = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def set_secret(self, raw_secret: str) -> None:
        self.secret_hash = make_password(raw_secret)

    def check_secret(self, raw_secret: str) -> bool:
        return check_password(raw_secret, self.secret_hash)

class CollectorRuntimeState(UUIDTimeStampedModel):
    collector = models.OneToOneField(Collector, on_delete=models.CASCADE, related_name="runtime_state")
    configured_devices = models.PositiveIntegerField(default=0)
    online_devices = models.PositiveIntegerField(default=0)
    degraded_devices = models.PositiveIntegerField(default=0)
    offline_devices = models.PositiveIntegerField(default=0)
    pending_batches = models.PositiveIntegerField(default=0)
    configuration_revision = models.PositiveBigIntegerField(default=1)
    scheduler_lag_seconds = models.FloatField(default=0)
    uptime_seconds = models.PositiveBigIntegerField(default=0)
    last_successful_upload_at = models.DateTimeField(null=True, blank=True)
