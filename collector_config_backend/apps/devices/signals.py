from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from apps.collection.services import bump_collector_revision
from .models import (
    BACnetIPConfiguration, BACnetMetricMapping, Device, DeviceEndpoint,
    ModbusRTUConfiguration, ModbusTCPConfiguration, ModbusMetricMapping,
    MQTTConfiguration, MQTTMetricMapping, SNMPConfiguration, SNMPMetricMapping,
)

CHILD_MODELS = (
    DeviceEndpoint,
    SNMPConfiguration,
    ModbusTCPConfiguration,
    ModbusRTUConfiguration,
    MQTTConfiguration,
    BACnetIPConfiguration,
    SNMPMetricMapping,
    ModbusMetricMapping,
    MQTTMetricMapping,
    BACnetMetricMapping,
)

@receiver(post_save, sender=Device)
@receiver(post_delete, sender=Device)
def device_changed(sender, instance, **kwargs):
    bump_collector_revision(instance.collector_id, f"Device {instance.external_id} changed")


def _child_changed(sender, instance, **kwargs):
    bump_collector_revision(instance.device.collector_id, f"{sender.__name__} changed for {instance.device.external_id}")

for model in CHILD_MODELS:
    post_save.connect(_child_changed, sender=model, weak=False)
    post_delete.connect(_child_changed, sender=model, weak=False)
