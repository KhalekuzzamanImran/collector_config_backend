import secrets

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import MetricDefinition, MetricValueType
from apps.collection.models import PollGroup, PollGroupMetric
from apps.collectors.models import Collector, CollectorCredential
from apps.devices.models import (
    Device,
    DeviceEndpoint,
    ModbusMetricMapping,
    ModbusTCPConfiguration,
    ProtocolType,
)


class Command(BaseCommand):
    help = "Create a demo collector and one Modbus TCP energy meter configuration"

    @transaction.atomic
    def handle(self, *args, **options):
        collector, _ = Collector.objects.get_or_create(
            code="DEMO-COL-01",
            defaults={
                "name": "Demo Collector 01",
                "organization_code": "DEMO",
                "site_code": "DEMO_SITE",
            },
        )

        raw_secret = secrets.token_urlsafe(32)
        credential, _ = CollectorCredential.objects.get_or_create(
            collector=collector,
            defaults={"client_id": "demo-collector-client", "secret_hash": ""},
        )
        credential.client_id = "demo-collector-client"
        credential.set_secret(raw_secret)
        credential.is_active = True
        credential.save()

        voltage, _ = MetricDefinition.objects.get_or_create(
            key="voltage_l1_v",
            defaults={
                "name": "Voltage L1",
                "canonical_unit": "V",
                "value_type": MetricValueType.FLOAT,
            },
        )
        power, _ = MetricDefinition.objects.get_or_create(
            key="active_power_kw",
            defaults={
                "name": "Active Power",
                "canonical_unit": "kW",
                "value_type": MetricValueType.FLOAT,
            },
        )

        device, _ = Device.objects.get_or_create(
            collector=collector,
            external_id="EM-001",
            defaults={
                "name": "Demo Main Incoming Meter",
                "protocol": ProtocolType.MODBUS_TCP,
            },
        )
        DeviceEndpoint.objects.update_or_create(
            device=device,
            defaults={"host": "192.168.26.126", "port": 502},
        )
        ModbusTCPConfiguration.objects.update_or_create(
            device=device,
            defaults={
                "unit_id": 1,
                "timeout_ms": 3000,
                "retry_count": 1,
                "max_registers_per_request": 100,
                "max_parallel_requests": 1,
                "gateway_key": "demo-gateway-01",
            },
        )
        ModbusMetricMapping.objects.update_or_create(
            device=device,
            metric=voltage,
            defaults={
                "function_code": 3,
                "register_address": 0,
                "register_count": 2,
                "data_type": "FLOAT32",
                "byte_order": "BIG",
                "word_order": "BIG",
                "scale": 1.0,
                "offset": 0.0,
            },
        )
        ModbusMetricMapping.objects.update_or_create(
            device=device,
            metric=power,
            defaults={
                "function_code": 3,
                "register_address": 4,
                "register_count": 2,
                "data_type": "FLOAT32",
                "byte_order": "BIG",
                "word_order": "BIG",
                "scale": 1.0,
                "offset": 0.0,
            },
        )

        group, _ = PollGroup.objects.update_or_create(
            device=device,
            key="REALTIME",
            defaults={
                "interval_seconds": 15,
                "timeout_ms": 3000,
                "retry_count": 1,
                "priority": 50,
                "jitter_seconds": 2,
                "enabled": True,
            },
        )
        PollGroupMetric.objects.get_or_create(poll_group=group, metric=voltage)
        PollGroupMetric.objects.get_or_create(poll_group=group, metric=power)

        collector.refresh_from_db()
        self.stdout.write(self.style.SUCCESS("Demo configuration created."))
        self.stdout.write(f"Collector ID: {collector.code}")
        self.stdout.write("Client ID: demo-collector-client")
        self.stdout.write(f"Client Secret: {raw_secret}")
        self.stdout.write(f"Current config revision: {collector.config_revision}")
        self.stdout.write(self.style.WARNING("Store the secret now; it is not retrievable later."))
