from django.contrib import admin
from .models import (
    Device, DeviceEndpoint, SNMPConfiguration, ModbusTCPConfiguration,
    ModbusRTUConfiguration, MQTTConfiguration, BACnetIPConfiguration,
    SNMPMetricMapping, ModbusMetricMapping, MQTTMetricMapping, BACnetMetricMapping,
)
for model in [Device, DeviceEndpoint, SNMPConfiguration, ModbusTCPConfiguration,
              ModbusRTUConfiguration, MQTTConfiguration, BACnetIPConfiguration,
              SNMPMetricMapping, ModbusMetricMapping, MQTTMetricMapping, BACnetMetricMapping]:
    admin.site.register(model)
