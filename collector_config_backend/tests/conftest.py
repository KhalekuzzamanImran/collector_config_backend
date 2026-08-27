import pytest
from rest_framework.test import APIClient
from apps.collectors.models import Collector, CollectorCredential

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def collector(db):
    collector = Collector.objects.create(
        code="COL-01",
        name="Collector 01",
        organization_code="ORG",
        site_code="SITE",
        config_revision=7,
    )
    credential = CollectorCredential.objects.create(
        collector=collector,
        client_id="collector-client",
        secret_hash="",
    )
    credential.set_secret("test-secret")
    credential.save()
    return collector

@pytest.fixture
def collector_token(api_client, collector):
    response = api_client.post(
        "/api/v1/collector/auth/token/",
        {"client_id": "collector-client", "client_secret": "test-secret"},
        format="json",
    )
    assert response.status_code == 200
    return response.data["access_token"]
