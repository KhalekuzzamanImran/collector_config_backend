from django.contrib import admin
from .models import TelemetryIngestionBatch, CollectorPollResult, TelemetryMeasurement, LatestTelemetry
admin.site.register(TelemetryIngestionBatch)
admin.site.register(CollectorPollResult)
admin.site.register(TelemetryMeasurement)
admin.site.register(LatestTelemetry)
