# Collector API Contract

## 1. Machine token

`POST /api/v1/collector/auth/token/`

Request:

```json
{"client_id":"collector-client","client_secret":"secret"}
```

Response:

```json
{"access_token":"...","token_type":"Bearer","expires_in":3600,"collector_id":"COL-01"}
```

## 2. Effective configuration

`GET /api/v1/collector/config/`

Header:

```text
Authorization: Bearer <token>
```

Representative response:

```json
{
  "collector_id": "COL-01",
  "revision": 7,
  "generated_at": "2026-08-27T13:00:00Z",
  "devices": [
    {
      "device_id": "EM-001",
      "name": "Main Incoming Meter",
      "enabled": true,
      "protocol": "MODBUS_TCP",
      "endpoint": {"host":"192.168.26.126","port":502},
      "protocol_settings": {
        "unit_id": 1,
        "timeout_ms": 3000,
        "retry_count": 1,
        "max_registers_per_request": 100,
        "max_parallel_requests": 1,
        "gateway_key": "gateway-01"
      },
      "poll_groups": [
        {
          "key":"REALTIME",
          "interval_seconds":15,
          "priority":50,
          "jitter_seconds":2,
          "metrics":[
            {
              "metric_id":"active_power_kw",
              "key":"active_power_kw",
              "name":"Active Power",
              "value_type":"FLOAT",
              "unit":"kW",
              "function_code":3,
              "register_address":4,
              "register_count":2,
              "data_type":"FLOAT32",
              "byte_order":"BIG",
              "word_order":"BIG",
              "scale":1.0,
              "offset":0.0
            }
          ]
        }
      ]
    }
  ]
}
```

The response uses ETag `"collector-config-<revision>"`.

## 3. Heartbeat

`POST /api/v1/collector/heartbeat/`

Stores runtime summary and updates collector last-seen status.

## 4. Telemetry batch

`POST /api/v1/collector/telemetry/batches/`

The request is idempotent by `batch_id`.
