"""Transactional services for AUREN device registration and capabilities."""

from django.db import transaction
from django.utils import timezone

from .models import Device, DeviceCapability

_UNSET = object()


class DeviceIdentifierConflict(Exception):
    """Raised when a device identifier belongs to another user."""


def _build_capabilities(device, capabilities_data):
    return [
        DeviceCapability(
            device=device,
            action=capability['action'],
            supported=capability['supported'],
            execution_mode=capability['execution_mode'],
            details=capability.get('details', {}),
        )
        for capability in capabilities_data
    ]


def _replace_device_capabilities(device, capabilities_data):
    device.capabilities.all().delete()
    DeviceCapability.objects.bulk_create(_build_capabilities(device, capabilities_data))


@transaction.atomic
def register_device(user, validated_data):
    """Create or idempotently update a device owned by the authenticated user."""
    data = dict(validated_data)
    capabilities = data.pop('capabilities', _UNSET)
    device_identifier = data['device_identifier']
    now = timezone.now()

    device = (
        Device.objects.select_for_update()
        .filter(device_identifier=device_identifier)
        .first()
    )

    if device is not None and device.owner_id != user.id:
        raise DeviceIdentifierConflict()

    if device is None:
        device = Device(
            owner=user,
            device_identifier=device_identifier,
            name=data['name'],
            manufacturer=data.get('manufacturer', ''),
            model=data.get('model', ''),
            android_version=data.get('android_version', ''),
            app_version=data.get('app_version', ''),
            status=data.get('status', Device.Status.ACTIVE),
            last_seen_at=now,
        )
        device.save()
        if capabilities is not _UNSET:
            _replace_device_capabilities(device, capabilities)
        return device, True

    for field in (
        'name',
        'manufacturer',
        'model',
        'android_version',
        'app_version',
        'status',
    ):
        if field in data:
            setattr(device, field, data[field])

    device.last_seen_at = now
    device.save()

    if capabilities is not _UNSET:
        _replace_device_capabilities(device, capabilities)

    return device, False


@transaction.atomic
def replace_capabilities(device, capabilities_data):
    """Atomically replace a device's reported capability set."""
    locked_device = Device.objects.select_for_update().get(pk=device.pk)
    _replace_device_capabilities(locked_device, capabilities_data)
    locked_device.last_seen_at = timezone.now()
    locked_device.save(update_fields=['last_seen_at', 'updated_at'])
    return list(locked_device.capabilities.all())
