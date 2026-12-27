"""Serializers for AUREN conversations and messages."""

from collections.abc import Mapping

from rest_framework import serializers

from .models import Conversation, Message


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


class ConversationSerializer(serializers.ModelSerializer):
    """Public representation of a conversation."""

    class Meta:
        model = Conversation
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class ConversationCreateSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate conversation creation input."""

    title = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True,
        default='',
    )


class MessageSerializer(serializers.ModelSerializer):
    """Public representation of a conversation message."""

    class Meta:
        model = Message
        fields = [
            'id',
            'role',
            'content',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class MessageCreateSerializer(StrictInputSerializerMixin, serializers.Serializer):
    """Validate public user-message creation input."""

    content = serializers.CharField(trim_whitespace=False)
    role = serializers.ChoiceField(
        choices=[Message.Role.USER],
        required=False,
        default=Message.Role.USER,
    )

    def validate_content(self, value):
        if not value.strip():
            raise serializers.ValidationError('Content must not be blank.')
        return value
