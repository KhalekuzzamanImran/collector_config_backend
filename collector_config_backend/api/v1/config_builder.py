from apps.devices.models import ProtocolType


def _metric_base(metric):
    return {
        "metric_id": metric.key,
        "key": metric.key,
        "name": metric.name,
        "value_type": metric.value_type,
        "unit": metric.canonical_unit,
    }


def _mapping_for(device, metric):
    if device.protocol == ProtocolType.SNMP:
        m = device.snmp_metric_mappings.get(metric=metric)
        return {**_metric_base(metric), "oid": m.oid, "data_type": m.data_type, "scale": m.scale, "offset": m.offset}
    if device.protocol in {ProtocolType.MODBUS_TCP, ProtocolType.MODBUS_RTU}:
        m = device.modbus_metric_mappings.get(metric=metric)
        return {
            **_metric_base(metric),
            "function_code": m.function_code,
            "register_address": m.register_address,
            "register_count": m.register_count,
            "data_type": m.data_type,
            "byte_order": m.byte_order,
            "word_order": m.word_order,
            "scale": m.scale,
            "offset": m.offset,
        }
    if device.protocol == ProtocolType.MQTT:
        m = device.mqtt_metric_mappings.get(metric=metric)
        return {**_metric_base(metric), "topic": m.topic, "payload_path": m.payload_path, "scale": m.scale, "offset": m.offset}
    if device.protocol == ProtocolType.BACNET_IP:
        m = device.bacnet_metric_mappings.get(metric=metric)
        return {
            **_metric_base(metric),
            "object_type": m.object_type,
            "object_instance": m.object_instance,
            "property_identifier": m.property_identifier,
            "array_index": m.array_index,
            "scale": m.scale,
            "offset": m.offset,
        }
    raise ValueError(f"Unsupported protocol {device.protocol}")


def _endpoint(device):
    e = device.endpoint
    if device.protocol == ProtocolType.MODBUS_RTU:
        return {
            "port": e.serial_port,
            "baud_rate": e.baud_rate,
            "data_bits": e.data_bits,
            "parity": e.parity,
            "stop_bits": e.stop_bits,
        }
    return {"host": e.host, "port": e.port}


def _protocol_settings(device):
    if device.protocol == ProtocolType.SNMP:
        c = device.snmp_config
        return {
            "version": c.version,
            "timeout_ms": c.timeout_ms,
            "retry_count": c.retry_count,
            "max_oids_per_request": c.max_oids_per_request,
            "community_secret_ref": c.community_secret_ref,
            "security_secret_ref": c.security_secret_ref,
        }
    if device.protocol == ProtocolType.MODBUS_TCP:
        c = device.modbus_tcp_config
        return {
            "unit_id": c.unit_id,
            "timeout_ms": c.timeout_ms,
            "retry_count": c.retry_count,
            "max_registers_per_request": c.max_registers_per_request,
            "max_parallel_requests": c.max_parallel_requests,
            "gateway_key": c.gateway_key,
        }
    if device.protocol == ProtocolType.MODBUS_RTU:
        c = device.modbus_rtu_config
        return {"unit_id": c.unit_id, "timeout_ms": c.timeout_ms, "retry_count": c.retry_count, "inter_frame_delay_ms": c.inter_frame_delay_ms}
    if device.protocol == ProtocolType.MQTT:
        c = device.mqtt_config
        return {
            "client_id": c.client_id,
            "qos": c.qos,
            "keepalive_seconds": c.keepalive_seconds,
            "tls": c.tls,
            "auth_secret_ref": c.auth_secret_ref,
            "topic_filters": c.topic_filters,
            "expected_interval_seconds": c.expected_interval_seconds,
            "stale_after_seconds": c.stale_after_seconds,
        }
    if device.protocol == ProtocolType.BACNET_IP:
        c = device.bacnet_ip_config
        return {
            "device_instance": c.device_instance,
            "network_number": c.network_number,
            "timeout_ms": c.timeout_ms,
            "retry_count": c.retry_count,
            "max_parallel_requests": c.max_parallel_requests,
        }
    raise ValueError(f"Unsupported protocol {device.protocol}")


def build_collector_config(collector):
    devices = collector.devices.filter(enabled=True).select_related("endpoint")
    payload_devices = []
    for device in devices:
        poll_groups = []
        for group in device.poll_groups.filter(enabled=True).prefetch_related("pollgroupmetric_set__metric"):
            metrics = []
            for link in group.pollgroupmetric_set.filter(enabled=True).select_related("metric"):
                metrics.append(_mapping_for(device, link.metric))
            poll_groups.append({
                "key": group.key,
                "interval_seconds": group.interval_seconds,
                "timeout_ms": group.timeout_ms,
                "retry_count": group.retry_count,
                "priority": group.priority,
                "jitter_seconds": group.jitter_seconds,
                "enabled": group.enabled,
                "metrics": metrics,
            })
        payload_devices.append({
            "device_id": device.external_id,
            "name": device.name,
            "enabled": device.enabled,
            "protocol": device.protocol,
            "endpoint": _endpoint(device),
            "protocol_settings": _protocol_settings(device),
            "poll_groups": poll_groups,
        })
    return {
        "collector_id": collector.code,
        "revision": collector.config_revision,
        "devices": payload_devices,
    }
