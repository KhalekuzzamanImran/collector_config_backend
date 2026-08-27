from django.contrib import admin
from .models import PollGroup, PollGroupMetric, ConfigurationRevision
admin.site.register(PollGroup)
admin.site.register(PollGroupMetric)
admin.site.register(ConfigurationRevision)
