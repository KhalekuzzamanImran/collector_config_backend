import uuid
from django.utils import timezone
from apps.catalog.models import MetricDefinition, MetricValueType
from apps.devices.models import Device, DeviceEndpoint, ModbusTCPConfiguration, ProtocolType
from apps.telemetry.models import LatestTelemetry, TelemetryIngestionBatch, TelemetryMeasurement


def setup_device(collector):
    metric = MetricDefinition.objects.create(
        key="active_power_kw", name="Active Power", canonical_unit="kW", value_type=MetricValueType.FLOAT
    )
    device = Device.objects.create(
        collector=collector, external_id="EM-001", name="Main Meter", protocol=ProtocolType.MODBUS_TCP
    )
    DeviceEndpoint.objects.create(device=device, host="192.168.1.10", port=502)
    ModbusTCPConfiguration.objects.create(device=device)
    return device, metric


def payload(batch_id, source_timestamp):
    return {
        "batch_id": str(batch_id),
        "collector_id": "COL-01",
        "configuration_revision": 7,
        "created_at": source_timestamp.isoformat(),
        "poll_results": [{
            "device_id": "EM-001",
            "poll_group": "REALTIME",
            "protocol": "MODBUS_TCP",
            "status": "SUCCESS",
            "started_at": source_timestamp.isoformat(),
            "completed_at": source_timestamp.isoformat(),
            "requested_metric_count": 1,
            "successful_metric_count": 1,
            "failed_metric_count": 0,
            "measurements": [{
                "metric_id": "active_power_kw",
                "value": 12.5,
                "quality": "GOOD",
                "source_timestamp": source_timestamp.isoformat(),
            }],
        }],
    }


def test_telemetry_batch_is_idempotent(api_client, collector, collector_token):
    setup_device(collector)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {collector_token}")
    batch_id = uuid.uuid4()
    now = timezone.now()
    first = api_client.post("/api/v1/collector/telemetry/batches/", payload(batch_id, now), format="json")
    second = api_client.post("/api/v1/collector/telemetry/batches/", payload(batch_id, now), format="json")
    assert first.status_code == 202
    assert second.status_code == 200
    assert second.data["duplicate"] is True
    assert TelemetryIngestionBatch.objects.count() == 1
    assert TelemetryMeasurement.objects.count() == 1


def test_latest_value_does_not_move_backwards(api_client, collector, collector_token):
    setup_device(collector)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {collector_token}")
    newer = timezone.now()
    older = newer - timezone.timedelta(minutes=5)
    api_client.post("/api/v1/collector/telemetry/batches/", payload(uuid.uuid4(), newer), format="json")
    old_payload = payload(uuid.uuid4(), older)
    old_payload["poll_results"][0]["measurements"][0]["value"] = 1.0
    api_client.post("/api/v1/collector/telemetry/batches/", old_payload, format="json")
    latest = LatestTelemetry.objects.get()
    assert latest.value_double == 12.5
    assert latest.source_timestamp == newer
