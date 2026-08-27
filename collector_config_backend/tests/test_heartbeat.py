from apps.collectors.models import CollectorRuntimeState


def test_heartbeat_is_collector_scoped(api_client, collector, collector_token):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {collector_token}")
    response = api_client.post(
        "/api/v1/collector/heartbeat/",
        {
            "collector_id": "COL-01",
            "state": "READY",
            "version": "1.0.0",
            "configuration_revision": 7,
            "uptime_seconds": 100,
            "configured_devices": 10,
            "online_devices": 9,
            "degraded_devices": 1,
            "offline_devices": 0,
            "pending_batches": 2,
            "scheduler_lag_seconds": 0.5,
        },
        format="json",
    )
    assert response.status_code == 200
    state = CollectorRuntimeState.objects.get(collector=collector)
    assert state.configured_devices == 10
    assert state.pending_batches == 2
