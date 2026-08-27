from django.db import models
from apps.common.models import UUIDTimeStampedModel

class MetricValueType(models.TextChoices):
    INTEGER = "INTEGER", "Integer"
    FLOAT = "FLOAT", "Float"
    BOOLEAN = "BOOLEAN", "Boolean"
    STRING = "STRING", "String"
    ENUM = "ENUM", "Enum"

class MetricDefinition(UUIDTimeStampedModel):
    key = models.CharField(max_length=120, unique=True)
    name = models.CharField(max_length=200)
    canonical_unit = models.CharField(max_length=50, blank=True)
    value_type = models.CharField(max_length=20, choices=MetricValueType.choices)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.key
