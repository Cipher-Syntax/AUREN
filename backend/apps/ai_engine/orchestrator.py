"""Provider-independent conversation orchestration for AUREN."""

from collections.abc import Mapping
from dataclasses import dataclass

from django.conf import settings

from apps.ai_engine.exceptions import (
    AIEngineError,
    AIProviderError,
    InvalidAIRequestError,
)
from apps.ai_engine.prompts import AUREN_SYSTEM_PROMPT
from apps.ai_engine.providers.configured_provider import get_configured_provider
from apps.ai_engine.schemas import (
    AIMessage,
    AIRequest,
    AIResponse,
    AIToolCall,
    AIToolDefinition,
)
from apps.conversations.models import Conversation, Message
from apps.conversations.services import create_conversation, create_message
from apps.devices.models import Device
from apps.tools.exceptions import ToolNotFoundError
from apps.tools.services import list_tools, validate_tool_request

CONTEXT_MESSAGE_ROLES = (Message.Role.USER, Message.Role.ASSISTANT)


@dataclass(frozen=True)
class AssistantCommandResult:
    """Persisted conversation and messages produced by a user command."""

    conversation: Conversation
    user_message: Message
    assistant_message: Message | None
    tool_requests: tuple[dict, ...] = ()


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


def _validate_device_id(device_id):
    if device_id is None:
        return None
    if (
        isinstance(device_id, bool)
        or not isinstance(device_id, int)
        or device_id < 1
    ):
        raise InvalidAIRequestError(
            'device_id must be a positive integer.'
        )
    return device_id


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


def _map_tool_definitions(registry_tools):
    return [
        AIToolDefinition(
            name=tool.get('name'),
            description=tool.get('description'),
            input_schema=tool.get('input_schema'),
        )
        for tool in registry_tools
    ]


def load_tool_definitions():
    """Return normalized provider tool definitions from the tool registry."""
    return _map_tool_definitions(list_tools())


def build_ai_request(conversation, *, max_messages=None, tools=None):
    """Build a normalized provider request with the static system instruction."""
    context_messages = load_conversation_context(
        conversation,
        max_messages=max_messages,
    )
    if tools is None:
        tools = load_tool_definitions()
    tool_definitions = tuple(tools)
    return AIRequest(
        messages=[
            AIMessage(role='system', content=AUREN_SYSTEM_PROMPT),
            *context_messages,
        ],
        tools=tool_definitions,
        tool_choice='auto' if tool_definitions else None,
    )


def validate_tool_calls(
    user,
    tool_calls,
    *,
    device=None,
    registry_tools=None,
):
    """Validate provider tool calls and return minimal execution requests."""
    _validate_user(user)
    if not isinstance(tool_calls, (list, tuple)):
        raise AIProviderError(
            'The AI provider returned invalid tool calls.'
        )

    if registry_tools is None:
        registry_tools = list_tools()
    tools_by_name = {tool['name']: tool for tool in registry_tools}

    seen_call_ids = set()
    execution_requests = []
    for call in tool_calls:
        if not isinstance(call, AIToolCall):
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(call.call_id, str) or not call.call_id.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(call.name, str) or not call.name.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(call.arguments, Mapping):
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if call.call_id in seen_call_ids:
            raise AIProviderError(
                'The AI provider returned duplicate tool call identifiers.'
            )
        seen_call_ids.add(call.call_id)

        tool = tools_by_name.get(call.name)
        if tool is None:
            raise ToolNotFoundError()

        if tool.get('required_capabilities') and device is None:
            raise Device.DoesNotExist()

        validated = validate_tool_request(
            user,
            call.name,
            call.arguments,
            device=device,
        )
        execution_requests.append(
            {
                'tool_call_id': call.call_id,
                'type': validated['type'],
                'arguments': validated['arguments'],
                'device_id': validated['device_id'],
                'requires_confirmation': validated['tool'][
                    'requires_confirmation'
                ],
            }
        )
    return execution_requests


def process_user_command(
    user,
    *,
    message,
    conversation_id=None,
    device_id=None,
    provider=None,
):
    """Persist a user command, generate a reply, and validate tool calls."""
    _validate_user(user)
    _validate_message(message)
    conversation_id = _validate_conversation_id(conversation_id)
    device_id = _validate_device_id(device_id)

    device = None
    if device_id is not None:
        device = Device.objects.get(pk=device_id, owner=user)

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

    registry_tools = list_tools()
    tool_definitions = _map_tool_definitions(registry_tools)
    ai_request = build_ai_request(conversation, tools=tool_definitions)

    if provider is None:
        provider = get_configured_provider()

    response = provider.generate_response(ai_request)
    if (
        not isinstance(response, AIResponse)
        or not isinstance(response.content, str)
        or not isinstance(response.tool_calls, (list, tuple))
    ):
        raise AIProviderError('The AI provider returned an invalid response.')
    for tool_call in response.tool_calls:
        if not isinstance(tool_call, AIToolCall):
            raise AIProviderError(
                'The AI provider returned an invalid response.'
            )
    if not response.content.strip() and not response.tool_calls:
        raise AIProviderError('The AI provider returned an invalid response.')

    tool_requests = []
    if response.tool_calls:
        tool_requests = validate_tool_calls(
            user,
            response.tool_calls,
            device=device,
            registry_tools=registry_tools,
        )

    assistant_message = None
    if response.content.strip():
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
        tool_requests=tuple(tool_requests),
    )
