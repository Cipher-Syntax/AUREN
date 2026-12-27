"""Serializers for AUREN device registration and capabilities."""

import re
from collections.abc import Mapping

from rest_framework import serializers

from .models import Device, DeviceCapability

ACTION_PATTERN = re.compile(r'^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$')


class StrictInputSerializerMixin:
    """Reject input fields that are not declared on the serializer."""

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = sorted(set(data.keys()) - set(self.fields.keys()))
            if unknown_fields:
                raise serializers.ValidationError({
                    field: ['This field is not allowed.'] for field in unknown_fields
                })
        return super().to_internal_value(data)


class DeviceSerializer(serializers.ModelSerializer):
    """Public representation of a registered device."""

    class Meta:
        model = Device
        fields = [
            'id',
            'device_identifier',
            'name',
            'manufacturer',
            'model',
            'android_version',
            'app_version',
            'status',
            'last_seen_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class CapabilitySerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate and represent a device capability."""

    action = serializers.CharField(max_length=100)
    supported = serializers.BooleanField()
    execution_mode = serializers.ChoiceField(choices=DeviceCapability.ExecutionMode.choices)
    details = serializers.JSONField(required=False, default=dict)

    def validate_action(self, value):
        if not ACTION_PATTERN.fullmatch(value):
            raise serializers.ValidationError('Enter a valid capability action identifier.')
        return value

    def validate_details(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Details must be a JSON object.')
        return value


def validate_unique_capability_actions(capabilities):
    actions = [capability['action'] for capability in capabilities]
    if len(actions) != len(set(actions)):
        raise serializers.ValidationError('Duplicate capability actions are not allowed.')
    return capabilities


class DeviceRegistrationSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate device registration and idempotent re-registration input."""

    device_identifier = serializers.CharField(max_length=128)
    name = serializers.CharField(max_length=100)
    manufacturer = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    model = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    android_version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )
    app_version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )
    status = serializers.ChoiceField(
        choices=Device.Status.choices,
        required=False,
    )
    capabilities = CapabilitySerializer(many=True, required=False)

    def validate_capabilities(self, value):
        return validate_unique_capability_actions(value)


class DeviceUpdateSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate partial device metadata and status updates."""

    name = serializers.CharField(max_length=100, required=False)
    manufacturer = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    model = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    android_version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )
    app_version = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )
    status = serializers.ChoiceField(
        choices=Device.Status.choices,
        required=False,
    )


class CapabilityReplacementSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate a complete device capability replacement payload."""

    capabilities = CapabilitySerializer(many=True, allow_empty=True)

    def validate_capabilities(self, value):
        return validate_unique_capability_actions(value)
