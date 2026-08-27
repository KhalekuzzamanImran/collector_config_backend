from django.db import transaction
from django.db.models import F
from apps.collectors.models import Collector
from .models import ConfigurationRevision

@transaction.atomic
def bump_collector_revision(collector_id: int, summary: str = "Configuration changed") -> int:
    Collector.objects.filter(pk=collector_id).update(config_revision=F("config_revision") + 1)
    collector = Collector.objects.get(pk=collector_id)
    ConfigurationRevision.objects.create(
        collector=collector,
        revision=collector.config_revision,
        summary=summary[:500],
    )
    return collector.config_revision
