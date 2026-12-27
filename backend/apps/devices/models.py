"""Device registration and capability models for AUREN."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Device(models.Model):
    """A user-owned Android device registered with AUREN."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'
        OFFLINE = 'offline', 'Offline'

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='devices',
    )
    device_identifier = models.CharField(max_length=128, unique=True)
    name = models.CharField(max_length=100)
    manufacturer = models.CharField(max_length=100, blank=True, default='')
    model = models.CharField(max_length=100, blank=True, default='')
    android_version = models.CharField(max_length=50, blank=True, default='')
    app_version = models.CharField(max_length=50, blank=True, default='')
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    last_seen_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.name} ({self.device_identifier})'


class DeviceCapability(models.Model):
    """A capability reported by a registered device."""

    class ExecutionMode(models.TextChoices):
        NORMAL = 'normal', 'Normal'
        ROOT = 'root', 'Root'
        BOTH = 'both', 'Both'

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name='capabilities',
    )
    action = models.CharField(max_length=100)
    supported = models.BooleanField()
    execution_mode = models.CharField(max_length=16, choices=ExecutionMode.choices)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['action']
        constraints = [
            models.UniqueConstraint(
                fields=['device', 'action'],
                name='unique_device_capability_action',
            ),
        ]

    def __str__(self):
        return f'{self.device.device_identifier}: {self.action}'
