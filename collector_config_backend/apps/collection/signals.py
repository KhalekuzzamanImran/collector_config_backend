from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from .models import PollGroup, PollGroupMetric
from .services import bump_collector_revision

@receiver(post_save, sender=PollGroup)
@receiver(post_delete, sender=PollGroup)
def poll_group_changed(sender, instance, **kwargs):
    bump_collector_revision(instance.device.collector_id, f"Poll group {instance.key} changed")

@receiver(post_save, sender=PollGroupMetric)
@receiver(post_delete, sender=PollGroupMetric)
def poll_group_metric_changed(sender, instance, **kwargs):
    bump_collector_revision(instance.poll_group.device.collector_id, "Poll group metric changed")
