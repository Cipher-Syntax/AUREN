"""Provider-independent conversation orchestration for AUREN."""

from dataclasses import dataclass

from django.conf import settings

from apps.ai_engine.exceptions import (
    AIEngineError,
    AIProviderError,
    InvalidAIRequestError,
)
from apps.ai_engine.prompts import AUREN_SYSTEM_PROMPT
from apps.ai_engine.providers.configured_provider import get_configured_provider
from apps.ai_engine.schemas import AIMessage, AIRequest, AIResponse
from apps.conversations.models import Conversation, Message
from apps.conversations.services import create_conversation, create_message

CONTEXT_MESSAGE_ROLES = (Message.Role.USER, Message.Role.ASSISTANT)


@dataclass(frozen=True)
class AssistantCommandResult:
    """Persisted conversation and messages produced by a user command."""

    conversation: Conversation
    user_message: Message
    assistant_message: Message


def _resolve_context_limit(max_messages):
    if max_messages is None:
        max_messages = getattr(settings, 'AI_CONTEXT_MAX_MESSAGES', None)
    if (
        isinstance(max_messages, bool)
        or not isinstance(max_messages, int)
        or max_messages <= 0
    ):
        raise AIEngineError(
            'AI_CONTEXT_MAX_MESSAGES must be a positive integer.'
        )
    return max_messages


def _validate_user(user):
    if (
        user is None
        or not getattr(user, 'is_authenticated', False)
        or getattr(user, 'pk', None) is None
    ):
        raise InvalidAIRequestError('An authenticated user is required.')
    return user


def _validate_message(message):
    if not isinstance(message, str) or not message.strip():
        raise InvalidAIRequestError('Message must be a nonblank string.')
    return message


def _validate_conversation_id(conversation_id):
    if conversation_id is None:
        return None
    if (
        isinstance(conversation_id, bool)
        or not isinstance(conversation_id, int)
        or conversation_id < 1
    ):
        raise InvalidAIRequestError(
            'conversation_id must be a positive integer.'
        )
    return conversation_id


def load_conversation_context(conversation, *, max_messages=None):
    """Return bounded chronological user/assistant context for a conversation."""
    limit = _resolve_context_limit(max_messages)
    messages = (
        Message.objects.filter(
            conversation=conversation,
            role__in=CONTEXT_MESSAGE_ROLES,
        )
        .order_by('-created_at', '-id')[:limit]
    )
    return [
        AIMessage(role=message.role, content=message.content)
        for message in reversed(list(messages))
    ]


def build_ai_request(conversation, *, max_messages=None):
    """Build a normalized provider request with the static system instruction."""
    context_messages = load_conversation_context(
        conversation,
        max_messages=max_messages,
    )
    return AIRequest(
        messages=[
            AIMessage(role='system', content=AUREN_SYSTEM_PROMPT),
            *context_messages,
        ],
    )


def process_user_command(
    user,
    *,
    message,
    conversation_id=None,
    provider=None,
):
    """Persist a user command, generate a reply, and persist the assistant message."""
    _validate_user(user)
    _validate_message(message)
    conversation_id = _validate_conversation_id(conversation_id)

    if conversation_id is not None:
        conversation = Conversation.objects.get(
            pk=conversation_id,
            owner=user,
        )
    else:
        conversation = create_conversation(user, {'title': ''})

    user_message = create_message(
        conversation,
        content=message,
        role=Message.Role.USER,
    )

    ai_request = build_ai_request(conversation)

    if provider is None:
        provider = get_configured_provider()

    response = provider.generate_response(ai_request)
    if (
        not isinstance(response, AIResponse)
        or not isinstance(response.content, str)
        or not response.content.strip()
    ):
        raise AIProviderError('The AI provider returned an invalid response.')

    assistant_message = create_message(
        conversation,
        content=response.content,
        role=Message.Role.ASSISTANT,
    )

    conversation.refresh_from_db()
    return AssistantCommandResult(
        conversation=conversation,
        user_message=user_message,
        assistant_message=assistant_message,
    )
