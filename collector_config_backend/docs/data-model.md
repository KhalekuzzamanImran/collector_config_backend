# Data Model

## Configuration

```text
Collector
  └── Device
       ├── DeviceEndpoint
       ├── ProtocolConfiguration (one matching protocol)
       ├── ProtocolMetricMapping
       └── PollGroup
            └── PollGroupMetric -> MetricDefinition
```

## Runtime / ingestion

```text
CollectorRuntimeState

TelemetryIngestionBatch
  └── CollectorPollResult
       └── TelemetryMeasurement

LatestTelemetry
  unique(device, metric)
```

`MetricDefinition` is protocol-independent. Protocol mapping tables define how a metric is read.
