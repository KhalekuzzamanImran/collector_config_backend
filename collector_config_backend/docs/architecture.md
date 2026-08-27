# Architecture

```text
Central Django Backend
├── Collector Identity & Machine Auth
├── Catalog / Metrics
├── Devices / Protocol Configuration
├── Collection Poll Groups
├── Effective Config Builder
├── Heartbeat
└── Telemetry Ingestion
        |
        | HTTPS
        v
Portable Edge Collector
├── SNMP
├── Modbus TCP
├── Modbus RTU
├── MQTT
└── BACnet/IP
```

The backend owns desired configuration and telemetry storage. The edge collector owns field execution.
The backend never needs direct access to the field device network.

## Effective configuration

The API compiles normalized database rows into the exact executable structure the edge collector expects:

- endpoint
- protocol settings
- poll groups
- metric mappings

The collector does not resolve profiles, ORM relationships, or device model metadata.

## Scaling boundary

Configuration traffic is low-volume and read-heavy. Telemetry ingestion is write-heavy. They are separate
Django apps and API services so telemetry can later be moved behind dedicated workers, queues, or TimescaleDB
without changing the collector configuration contract.
