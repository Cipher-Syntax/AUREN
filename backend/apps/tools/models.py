"""Application-managed tool definition model for AUREN."""

from django.db import models


class ToolDefinition(models.Model):
    """A predefined, application-managed device action available to AUREN."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    input_schema = models.JSONField(default=dict)
    required_capabilities = models.JSONField(default=list)
    permission_requirements = models.JSONField(default=list)
    requires_confirmation = models.BooleanField(default=False)
    expected_result = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
