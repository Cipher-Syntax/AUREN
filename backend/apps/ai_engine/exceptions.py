"""Typed errors for AUREN's AI provider layer."""


class AIEngineError(Exception):
    """Base error for AI engine provider and request failures."""

    code = 'AI_ENGINE_ERROR'
    default_message = 'The AI request could not be processed.'

    def __init__(self, message=None):
        self.message = message or self.default_message
        super().__init__(self.message)


class AIProviderNotConfiguredError(AIEngineError):
    """Raised when AI provider settings are missing or invalid."""

    code = 'AI_PROVIDER_NOT_CONFIGURED'
    default_message = 'The AI provider is not configured.'


class InvalidAIRequestError(AIEngineError):
    """Raised when a normalized AI provider request is invalid."""

    code = 'INVALID_AI_REQUEST'
    default_message = 'The AI request is invalid.'


class AIProviderError(AIEngineError):
    """Raised when the AI provider fails or returns a malformed response."""

    code = 'AI_PROVIDER_ERROR'
    default_message = 'The AI provider could not process the request.'


class AIProviderNetworkError(AIEngineError):
    """Raised when the AI provider cannot be reached."""

    code = 'NETWORK_UNAVAILABLE'
    default_message = 'The AI provider is currently unreachable.'


class AIProviderTimeoutError(AIEngineError):
    """Raised when an AI provider request times out."""

    code = 'OPERATION_TIMEOUT'
    default_message = 'The AI provider request timed out.'
