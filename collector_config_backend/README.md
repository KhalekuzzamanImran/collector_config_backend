# Collector Configuration Backend

Central Django/DRF backend for the Portable Multi-Protocol Edge Collector Service.

It provides four collector-facing APIs:

- `POST /api/v1/collector/auth/token/`
- `GET /api/v1/collector/config/`
- `POST /api/v1/collector/heartbeat/`
- `POST /api/v1/collector/telemetry/batches/`

The collector authenticates as a machine, downloads only its assigned effective configuration,
executes SNMP/Modbus/MQTT/BACnet work locally, then sends normalized telemetry back in batches.

## Domain separation

- `apps.collectors`: collector identity, machine credential, runtime state
- `apps.catalog`: canonical metric definitions
- `apps.devices`: devices, endpoints, protocol settings, protocol metric mappings
- `apps.collection`: poll groups and configuration revisions
- `apps.telemetry`: idempotent ingestion batches, poll summaries, historical measurements, latest values
- `api/v1`: collector-facing API contract

## Local setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e '.[dev]'
python manage.py makemigrations collectors catalog devices collection telemetry
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Create a collector machine credential:

```bash
python manage.py create_collector \
  --code DPQSL-COL-01 \
  --name "DPQSL Collector 01" \
  --organization DEBONAIR \
  --site DPQSL_MAIN_FACTORY
```

The command prints the client secret once. Store it securely.

## Collector bootstrap example

```env
SERVER_BASE_URL=http://127.0.0.1:8000
AUTH_API_PATH=/api/v1/collector/auth/token/
CONFIG_API_PATH=/api/v1/collector/config/
TELEMETRY_API_PATH=/api/v1/collector/telemetry/batches/
HEARTBEAT_API_PATH=/api/v1/collector/heartbeat/
COLLECTOR_ID=DPQSL-COL-01
CLIENT_ID=dpqsl-col-01-client
CLIENT_SECRET=<generated-secret>
```

## Authentication flow

```http
POST /api/v1/collector/auth/token/
Content-Type: application/json

{
  "client_id": "dpqsl-col-01-client",
  "client_secret": "..."
}
```

Use the returned token:

```http
Authorization: Bearer <access_token>
```

## Configuration API

`GET /api/v1/collector/config/` returns a collector-ready effective configuration. It supports
`ETag` / `If-None-Match`, allowing the edge collector to skip downloads when its revision is unchanged.

## Telemetry ingestion

The telemetry endpoint is idempotent by `batch_id`. Replaying the same accepted batch returns success
without inserting duplicate telemetry.

Historical values are written to `TelemetryMeasurement`; `LatestTelemetry` is updated only if the incoming
`source_timestamp` is not older than the currently stored latest value.

## Production notes

- Use PostgreSQL in production.
- The included telemetry persistence is correct for integration and moderate scale, but high-volume production
  ingestion should evolve to bulk insert / PostgreSQL COPY and TimescaleDB hypertables.
- Move machine secrets to a proper secret manager for production.
- Place the API behind TLS.
- Add tenant/organization models or integrate this backend with the existing Debonair identity/tenancy domain.

## Validation

After dependencies are installed:

```bash
python manage.py check
python manage.py makemigrations --check
pytest
ruff check .
docker compose config
```

## Quick end-to-end demo

After migrations:

```bash
python manage.py seed_demo_collector
```

This creates one demo collector and one Modbus TCP device (`EM-001`) with a REALTIME poll group and sample voltage/power mappings. The command prints a new client secret exactly once.

See `docs/integration-guide.md` for the exact collector bootstrap variables and request lifecycle.

## Backend health

```http
GET /health/
```

Expected response:

```json
{"status":"ok","service":"collector-config-backend"}
```

## Important integration boundary

The backend owns desired configuration, collector assignment, revisioning, telemetry acceptance, and latest/history state. The edge collector owns field-network execution, local scheduling, protocol concurrency, buffering during backend outage, and protocol-specific diagnostics.
