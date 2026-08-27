from django.core.exceptions import ValidationError
from django.db import models
from apps.common.models import UUIDTimeStampedModel
from apps.collectors.models import Collector
from apps.catalog.models import MetricDefinition

class ProtocolType(models.TextChoices):
    SNMP = "SNMP", "SNMP"
    MODBUS_TCP = "MODBUS_TCP", "Modbus TCP"
    MODBUS_RTU = "MODBUS_RTU", "Modbus RTU"
    MQTT = "MQTT", "MQTT"
    BACNET_IP = "BACNET_IP", "BACnet/IP"

class Device(UUIDTimeStampedModel):
    collector = models.ForeignKey(Collector, on_delete=models.PROTECT, related_name="devices")
    external_id = models.CharField(max_length=120)
    name = models.CharField(max_length=200)
    protocol = models.CharField(max_length=20, choices=ProtocolType.choices)
    enabled = models.BooleanField(default=True)
    priority = models.PositiveSmallIntegerField(default=50)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["collector", "external_id"], name="uq_device_collector_external")]

    def __str__(self):
        return self.external_id

class DeviceEndpoint(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="endpoint")
    host = models.CharField(max_length=255, blank=True)
    port = models.PositiveIntegerField(null=True, blank=True)
    serial_port = models.CharField(max_length=100, blank=True)
    baud_rate = models.PositiveIntegerField(null=True, blank=True)
    data_bits = models.PositiveSmallIntegerField(null=True, blank=True)
    parity = models.CharField(max_length=10, blank=True)
    stop_bits = models.FloatField(null=True, blank=True)

    def clean(self):
        if self.device.protocol == ProtocolType.MODBUS_RTU:
            if not self.serial_port:
                raise ValidationError("serial_port is required for MODBUS_RTU")
        elif self.device.protocol != ProtocolType.MQTT or self.host:
            if not self.host:
                raise ValidationError("host is required for IP based protocols")
        if self.port is not None and not 1 <= self.port <= 65535:
            raise ValidationError("port must be between 1 and 65535")

class SNMPConfiguration(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="snmp_config")
    version = models.CharField(max_length=10, choices=[("1","v1"),("2c","v2c"),("3","v3")])
    timeout_ms = models.PositiveIntegerField(default=3000)
    retry_count = models.PositiveSmallIntegerField(default=1)
    max_oids_per_request = models.PositiveSmallIntegerField(default=20)
    community_secret_ref = models.CharField(max_length=255, blank=True)
    security_secret_ref = models.CharField(max_length=255, blank=True)

class ModbusTCPConfiguration(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="modbus_tcp_config")
    unit_id = models.PositiveSmallIntegerField(default=1)
    timeout_ms = models.PositiveIntegerField(default=3000)
    retry_count = models.PositiveSmallIntegerField(default=1)
    max_registers_per_request = models.PositiveSmallIntegerField(default=100)
    max_parallel_requests = models.PositiveSmallIntegerField(default=1)
    gateway_key = models.CharField(max_length=120, blank=True)

class ModbusRTUConfiguration(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="modbus_rtu_config")
    unit_id = models.PositiveSmallIntegerField(default=1)
    timeout_ms = models.PositiveIntegerField(default=3000)
    retry_count = models.PositiveSmallIntegerField(default=1)
    inter_frame_delay_ms = models.PositiveIntegerField(default=0)

class MQTTConfiguration(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="mqtt_config")
    client_id = models.CharField(max_length=150, blank=True)
    qos = models.PositiveSmallIntegerField(default=0)
    keepalive_seconds = models.PositiveIntegerField(default=60)
    tls = models.BooleanField(default=True)
    auth_secret_ref = models.CharField(max_length=255, blank=True)
    topic_filters = models.JSONField(default=list)
    expected_interval_seconds = models.PositiveIntegerField(null=True, blank=True)
    stale_after_seconds = models.PositiveIntegerField(null=True, blank=True)

class BACnetIPConfiguration(UUIDTimeStampedModel):
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="bacnet_ip_config")
    device_instance = models.PositiveIntegerField(null=True, blank=True)
    network_number = models.PositiveIntegerField(null=True, blank=True)
    timeout_ms = models.PositiveIntegerField(default=3000)
    retry_count = models.PositiveSmallIntegerField(default=1)
    max_parallel_requests = models.PositiveSmallIntegerField(default=1)

class SNMPMetricMapping(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="snmp_metric_mappings")
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    oid = models.CharField(max_length=255)
    data_type = models.CharField(max_length=50, blank=True)
    scale = models.FloatField(default=1)
    offset = models.FloatField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["device", "metric"], name="uq_snmp_device_metric")]

class ModbusMetricMapping(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="modbus_metric_mappings")
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    function_code = models.PositiveSmallIntegerField()
    register_address = models.PositiveIntegerField()
    register_count = models.PositiveSmallIntegerField(default=1)
    data_type = models.CharField(max_length=30)
    byte_order = models.CharField(max_length=10, default="BIG")
    word_order = models.CharField(max_length=10, default="BIG")
    scale = models.FloatField(default=1)
    offset = models.FloatField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["device", "metric"], name="uq_modbus_device_metric")]

class MQTTMetricMapping(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="mqtt_metric_mappings")
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    topic = models.CharField(max_length=500)
    payload_path = models.CharField(max_length=500)
    scale = models.FloatField(default=1)
    offset = models.FloatField(default=0)

class BACnetMetricMapping(UUIDTimeStampedModel):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="bacnet_metric_mappings")
    metric = models.ForeignKey(MetricDefinition, on_delete=models.PROTECT)
    object_type = models.CharField(max_length=100)
    object_instance = models.PositiveIntegerField()
    property_identifier = models.CharField(max_length=100, default="presentValue")
    array_index = models.IntegerField(null=True, blank=True)
    scale = models.FloatField(default=1)
    offset = models.FloatField(default=0)
