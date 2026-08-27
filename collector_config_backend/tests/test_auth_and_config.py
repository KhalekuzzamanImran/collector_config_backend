from apps.catalog.models import MetricDefinition, MetricValueType
from apps.collection.models import PollGroup, PollGroupMetric
from apps.devices.models import Device, DeviceEndpoint, ModbusMetricMapping, ModbusTCPConfiguration, ProtocolType


def test_machine_auth_rejects_wrong_secret(api_client, collector):
    response = api_client.post(
        "/api/v1/collector/auth/token/",
        {"client_id": "collector-client", "client_secret": "wrong"},
        format="json",
    )
    assert response.status_code == 401


def test_effective_config_for_modbus_device(api_client, collector, collector_token):
    metric = MetricDefinition.objects.create(
        key="voltage_l1_v", name="Voltage L1", canonical_unit="V", value_type=MetricValueType.FLOAT
    )
    device = Device.objects.create(
        collector=collector, external_id="EM-001", name="Main Meter", protocol=ProtocolType.MODBUS_TCP
    )
    DeviceEndpoint.objects.create(device=device, host="192.168.1.10", port=502)
    ModbusTCPConfiguration.objects.create(device=device, unit_id=1, timeout_ms=2000)
    ModbusMetricMapping.objects.create(
        device=device, metric=metric, function_code=3, register_address=0, register_count=2,
        data_type="FLOAT32", byte_order="BIG", word_order="BIG"
    )
    group = PollGroup.objects.create(device=device, key="REALTIME", interval_seconds=15)
    PollGroupMetric.objects.create(poll_group=group, metric=metric)

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {collector_token}")
    response = api_client.get("/api/v1/collector/config/")
    assert response.status_code == 200
    assert response.data["collector_id"] == "COL-01"
    assert response.data["revision"] == 7
    assert response.data["devices"][0]["device_id"] == "EM-001"
    assert response.data["devices"][0]["protocol"] == "MODBUS_TCP"
    assert response.data["devices"][0]["poll_groups"][0]["metrics"][0]["register_address"] == 0


def test_config_etag_returns_304(api_client, collector, collector_token):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {collector_token}")
    response = api_client.get("/api/v1/collector/config/", HTTP_IF_NONE_MATCH='"collector-config-7"')
    assert response.status_code == 304
