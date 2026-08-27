# General Collector Integration Guide

This backend is designed to be the central configuration and telemetry endpoint for the Portable Multi-Protocol Edge Collector.

## Bootstrap values in the collector

```env
SERVER_BASE_URL=http://127.0.0.1:8000
AUTH_API_PATH=/api/v1/collector/auth/token/
CONFIG_API_PATH=/api/v1/collector/config/
TELEMETRY_API_PATH=/api/v1/collector/telemetry/batches/
HEARTBEAT_API_PATH=/api/v1/collector/heartbeat/
COLLECTOR_ID=DEMO-COL-01
CLIENT_ID=demo-collector-client
CLIENT_SECRET=<generated-secret>
```

## Connection lifecycle

```text
Collector starts
    -> POST auth/token
    -> GET collector/config with Bearer token
    -> validate and cache effective configuration
    -> poll/subscribe to assigned field devices
    -> put normalized results into the collector local durable outbox
    -> POST telemetry/batches
    -> POST heartbeat periodically
    -> repeat GET config using If-None-Match
```

## Configuration refresh

The configuration endpoint returns an ETag:

```text
ETag: "collector-config-<revision>"
```

The collector should send the last ETag:

```text
If-None-Match: "collector-config-12"
```

If unchanged, the backend returns `304 Not Modified`. Model, endpoint, protocol configuration, metric mapping, and poll-group changes automatically bump the collector revision.

## Telemetry idempotency

Each collector upload must use a stable UUID `batch_id`. If the collector retries the same accepted batch after a lost HTTP response, the backend returns a successful duplicate response and does not insert measurements again.

## Security boundary

Machine credentials identify exactly one collector. The bearer token is signed and time-limited. Configuration and telemetry operations are always scoped to the authenticated collector; a collector cannot submit telemetry for another collector's device.

## Recommended first integration test

1. Run migrations and start the backend.
2. Run `python manage.py seed_demo_collector`.
3. Copy the printed client ID/secret into the collector bootstrap environment.
4. Start the collector.
5. Confirm token acquisition succeeds.
6. Confirm the collector downloads `EM-001` as `MODBUS_TCP`.
7. If `192.168.26.126:502` is not reachable in your test network, change the demo endpoint in Django Admin.
8. Confirm heartbeat updates the collector runtime state.
9. Confirm telemetry batches appear under Telemetry Ingestion Batches and Latest Telemetry.
