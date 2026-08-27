from apps.devices.models import Device, ProtocolType


def test_device_change_bumps_collector_revision(collector):
    initial = collector.config_revision
    Device.objects.create(
        collector=collector,
        external_id="D-01",
        name="Device 1",
        protocol=ProtocolType.SNMP,
    )
    collector.refresh_from_db()
    assert collector.config_revision == initial + 1
    assert collector.revisions.filter(revision=collector.config_revision).exists()
