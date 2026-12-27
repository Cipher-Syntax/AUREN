"""Transactional services for AUREN conversations and messages."""

from django.db import transaction

from .models import Conversation, Message


@transaction.atomic
def create_conversation(owner, validated_data):
    """Create a conversation owned by the authenticated user."""
    return Conversation.objects.create(
        owner=owner,
        title=validated_data.get('title', ''),
    )


@transaction.atomic
def create_message(conversation, *, content, role=Message.Role.USER):
    """Create a message and refresh the parent conversation's activity timestamp."""
    message = Message.objects.create(
        conversation=conversation,
        role=role,
        content=content,
    )
    conversation.save(update_fields=['updated_at'])
    return message


@transaction.atomic
def delete_conversation(conversation):
    """Delete a conversation and its cascaded messages."""
    conversation.delete()
