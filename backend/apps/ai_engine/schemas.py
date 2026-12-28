"""Normalized provider-independent AI request and response schemas."""

from collections.abc import Mapping
import copy
from dataclasses import dataclass
import math

from .exceptions import AIProviderError, InvalidAIRequestError

ALLOWED_MESSAGE_ROLES = frozenset({'system', 'user', 'assistant'})


@dataclass(frozen=True)
class AIMessage:
    """A normalized conversational message sent to or returned by a provider."""

    role: str
    content: str

    def __post_init__(self):
        if not isinstance(self.role, str) or self.role not in ALLOWED_MESSAGE_ROLES:
            raise InvalidAIRequestError(
                'Message role must be one of: system, user, assistant.'
            )
        if not isinstance(self.content, str) or not self.content.strip():
            raise InvalidAIRequestError(
                'Message content must be a nonblank string.'
            )


@dataclass(frozen=True)
class AIToolDefinition:
    """A normalized tool definition exposed to an AI provider."""

    name: str
    description: str
    input_schema: dict

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise InvalidAIRequestError(
                'Tool name must be a nonblank string.'
            )
        if not isinstance(self.description, str) or not self.description.strip():
            raise InvalidAIRequestError(
                'Tool description must be a nonblank string.'
            )
        if (
            not isinstance(self.input_schema, Mapping)
            or self.input_schema.get('type') != 'object'
        ):
            raise InvalidAIRequestError(
                'Tool input schema must be a JSON object schema.'
            )
        object.__setattr__(
            self,
            'input_schema',
            copy.deepcopy(dict(self.input_schema)),
        )


@dataclass(frozen=True)
class AIToolCall:
    """A normalized structured tool call returned by an AI provider."""

    call_id: str
    name: str
    arguments: dict

    def __post_init__(self):
        if not isinstance(self.call_id, str) or not self.call_id.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(self.name, str) or not self.name.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(self.arguments, Mapping):
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        object.__setattr__(
            self,
            'arguments',
            copy.deepcopy(dict(self.arguments)),
        )


@dataclass(frozen=True)
class AIRequest:
    """A normalized provider request containing ordered text messages."""

    messages: tuple[AIMessage, ...]
    temperature: float | None = None
    max_output_tokens: int | None = None
    tools: tuple[AIToolDefinition, ...] = ()
    tool_choice: str | None = None

    def __post_init__(self):
        if not isinstance(self.messages, (list, tuple)):
            raise InvalidAIRequestError(
                'Messages must be a nonempty list or tuple of AIMessage objects.'
            )
        if not self.messages:
            raise InvalidAIRequestError('At least one message is required.')

        for message in self.messages:
            if not isinstance(message, AIMessage):
                raise InvalidAIRequestError(
                    'Messages must contain only AIMessage objects.'
                )

        object.__setattr__(self, 'messages', tuple(self.messages))

        if not isinstance(self.tools, (list, tuple)):
            raise InvalidAIRequestError(
                'Tools must be a list or tuple of AIToolDefinition objects.'
            )
        for tool in self.tools:
            if not isinstance(tool, AIToolDefinition):
                raise InvalidAIRequestError(
                    'Tools must contain only AIToolDefinition objects.'
                )
        tool_names = [tool.name for tool in self.tools]
        if len(tool_names) != len(set(tool_names)):
            raise InvalidAIRequestError('Tool names must be unique.')
        object.__setattr__(self, 'tools', tuple(self.tools))

        if self.tool_choice is not None:
            if self.tool_choice != 'auto':
                raise InvalidAIRequestError(
                    "tool_choice must be 'auto' or None."
                )
            if not self.tools:
                raise InvalidAIRequestError(
                    'tool_choice requires at least one tool.'
                )

        if self.temperature is not None:
            if isinstance(self.temperature, bool) or not isinstance(
                self.temperature, (int, float)
            ):
                raise InvalidAIRequestError(
                    'Temperature must be a finite number between 0.0 and 2.0.'
                )
            try:
                is_finite = math.isfinite(self.temperature)
            except (TypeError, OverflowError):
                is_finite = False
            if not is_finite or not 0.0 <= self.temperature <= 2.0:
                raise InvalidAIRequestError(
                    'Temperature must be a finite number between 0.0 and 2.0.'
                )

        if self.max_output_tokens is not None:
            if (
                isinstance(self.max_output_tokens, bool)
                or not isinstance(self.max_output_tokens, int)
                or self.max_output_tokens < 1
            ):
                raise InvalidAIRequestError(
                    'max_output_tokens must be an integer greater than or equal to 1.'
                )


@dataclass(frozen=True)
class AIUsage:
    """Token usage reported by an AI provider."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None

    def __post_init__(self):
        for field_name in ('input_tokens', 'output_tokens', 'total_tokens'):
            value = getattr(self, field_name)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise AIProviderError(
                    'The AI provider returned invalid usage metadata.'
                )


@dataclass(frozen=True)
class AIResponse:
    """A normalized AI provider response containing generated text and tool calls."""

    content: str
    model: str
    finish_reason: str
    usage: AIUsage
    tool_calls: tuple[AIToolCall, ...] = ()

    def __post_init__(self):
        if not isinstance(self.content, str):
            raise AIProviderError(
                'The AI provider returned an invalid response.'
            )
        if not isinstance(self.tool_calls, (list, tuple)):
            raise AIProviderError(
                'The AI provider returned invalid tool calls.'
            )
        for tool_call in self.tool_calls:
            if not isinstance(tool_call, AIToolCall):
                raise AIProviderError(
                    'The AI provider returned invalid tool calls.'
                )
        object.__setattr__(self, 'tool_calls', tuple(self.tool_calls))
