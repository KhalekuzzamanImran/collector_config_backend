from django.contrib import admin
from .models import Collector, CollectorCredential, CollectorRuntimeState
admin.site.register(Collector)
admin.site.register(CollectorCredential)
admin.site.register(CollectorRuntimeState)
