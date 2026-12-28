"""Serializers for AUREN assistant commands."""

from collections.abc import Mapping

from rest_framework import serializers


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


class StrictCharField(serializers.CharField):
    """String field that rejects non-string input without coercion."""

    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail('invalid')
        return super().to_internal_value(data)


class StrictIntegerField(serializers.IntegerField):
    """Integer field that rejects non-integer input without coercion."""

    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, int):
            self.fail('invalid')
        return super().to_internal_value(data)


class AssistantCommandSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate assistant command input."""

    message = StrictCharField(trim_whitespace=False)
    conversation_id = StrictIntegerField(min_value=1, required=False)
    device_id = StrictIntegerField(min_value=1, required=False)

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError('Message must not be blank.')
        return value
