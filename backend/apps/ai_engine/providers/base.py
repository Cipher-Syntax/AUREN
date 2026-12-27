"""Provider-independent AI provider interface."""

from abc import ABC, abstractmethod

from apps.ai_engine.schemas import AIRequest, AIResponse


class AIProvider(ABC):
    """Abstract interface implemented by configured AI providers."""

    provider_name: str

    @abstractmethod
    def generate_response(self, request: AIRequest) -> AIResponse:
        """Send normalized text messages to the provider and return a normalized response."""
