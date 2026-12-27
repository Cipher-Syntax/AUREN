"""Normalized provider-independent AI request and response schemas."""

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
class AIRequest:
    """A normalized provider request containing ordered text messages."""

    messages: tuple[AIMessage, ...]
    temperature: float | None = None
    max_output_tokens: int | None = None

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
    """A normalized AI provider response containing generated text."""

    content: str
    model: str
    finish_reason: str
    usage: AIUsage
