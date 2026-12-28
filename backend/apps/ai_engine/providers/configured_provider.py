"""Configured OpenRouter provider implementation."""

from collections.abc import Mapping
import json
import math
from urllib.parse import urlparse

from django.conf import settings
import openai

from apps.ai_engine.exceptions import (
    AIProviderError,
    AIProviderNetworkError,
    AIProviderNotConfiguredError,
    AIProviderTimeoutError,
    InvalidAIRequestError,
)
from apps.ai_engine.providers.base import AIProvider
from apps.ai_engine.schemas import AIRequest, AIResponse, AIToolCall, AIUsage

DEFAULT_BASE_URL = 'https://openrouter.ai/api/v1'


def _validate_nonblank_string(value, setting_name):
    if not isinstance(value, str) or not value.strip():
        raise AIProviderNotConfiguredError(
            f'{setting_name} must be a nonblank string.'
        )
    return value


def _validate_base_url(base_url):
    if base_url is None:
        return DEFAULT_BASE_URL
    if isinstance(base_url, str) and not base_url.strip():
        return DEFAULT_BASE_URL
    if not isinstance(base_url, str):
        raise AIProviderNotConfiguredError(
            'AI_BASE_URL must be a valid http or https URL.'
        )

    try:
        parsed = urlparse(base_url)
    except (TypeError, ValueError) as exc:
        raise AIProviderNotConfiguredError(
            'AI_BASE_URL must be a valid http or https URL.'
        ) from exc

    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise AIProviderNotConfiguredError(
            'AI_BASE_URL must be a valid http or https URL.'
        )
    return base_url


def _validate_timeout_seconds(timeout_seconds):
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
    ):
        raise AIProviderNotConfiguredError(
            'AI_TIMEOUT_SECONDS must be a positive number.'
        )
    try:
        is_finite = math.isfinite(timeout_seconds)
    except (TypeError, OverflowError):
        is_finite = False
    if not is_finite or timeout_seconds <= 0:
        raise AIProviderNotConfiguredError(
            'AI_TIMEOUT_SECONDS must be a positive number.'
        )
    return timeout_seconds


def _validate_max_retries(max_retries):
    if (
        isinstance(max_retries, bool)
        or not isinstance(max_retries, int)
        or max_retries < 0
    ):
        raise AIProviderNotConfiguredError(
            'AI_MAX_RETRIES must be a non-negative integer.'
        )
    return max_retries


def _get_usage_value(usage, field_name):
    if isinstance(usage, Mapping):
        return usage.get(field_name)
    return getattr(usage, field_name, None)


def _normalize_token_count(usage, field_name):
    value = _get_usage_value(usage, field_name)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AIProviderError(
            'The AI provider returned invalid usage metadata.'
        )
    return value


def _normalize_usage(usage):
    if usage is None:
        return AIUsage()
    return AIUsage(
        input_tokens=_normalize_token_count(usage, 'input_tokens'),
        output_tokens=_normalize_token_count(usage, 'output_tokens'),
        total_tokens=_normalize_token_count(usage, 'total_tokens'),
    )


def _get_item_value(item, field_name):
    if isinstance(item, Mapping):
        return item.get(field_name)
    return getattr(item, field_name, None)


def _normalize_tool_calls(response):
    output = getattr(response, 'output', None)
    if output is None:
        return ()
    if not isinstance(output, (list, tuple)):
        raise AIProviderError(
            'The AI provider returned an invalid response.'
        )

    tool_calls = []
    for item in output:
        if _get_item_value(item, 'type') != 'function_call':
            continue

        call_id = _get_item_value(item, 'call_id')
        name = _get_item_value(item, 'name')
        raw_arguments = _get_item_value(item, 'arguments')
        if not isinstance(call_id, str) or not call_id.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(name, str) or not name.strip():
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        if not isinstance(raw_arguments, str):
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        try:
            arguments = json.loads(raw_arguments)
        except (TypeError, ValueError) as exc:
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            ) from exc
        if not isinstance(arguments, dict):
            raise AIProviderError(
                'The AI provider returned an invalid tool call.'
            )
        tool_calls.append(
            AIToolCall(
                call_id=call_id,
                name=name,
                arguments=arguments,
            )
        )
    return tuple(tool_calls)


def _normalize_response(response):
    if response is None:
        raise AIProviderError('The AI provider returned an invalid response.')

    try:
        if getattr(response, 'status', None) != 'completed':
            raise AIProviderError(
                'The AI provider did not return a completed response.'
            )

        raw_content = getattr(response, 'output_text', None)
        if raw_content is None:
            content = ''
        elif not isinstance(raw_content, str):
            raise AIProviderError(
                'The AI provider returned an invalid response.'
            )
        elif not raw_content.strip():
            content = ''
        else:
            content = raw_content

        tool_calls = _normalize_tool_calls(response)
        if not content and not tool_calls:
            raise AIProviderError(
                'The AI provider returned an empty response.'
            )

        model = getattr(response, 'model', None)
        if not isinstance(model, str) or not model.strip():
            raise AIProviderError(
                'The AI provider returned an invalid model.'
            )

        usage = _normalize_usage(getattr(response, 'usage', None))
    except AIProviderError:
        raise
    except Exception as exc:
        raise AIProviderError(
            'The AI provider returned an invalid response.'
        ) from exc

    return AIResponse(
        content=content,
        model=model,
        finish_reason='completed',
        usage=usage,
        tool_calls=tool_calls,
    )


class OpenRouterProvider(AIProvider):
    """AI provider backed by OpenRouter's OpenAI-compatible Responses API."""

    provider_name = 'openrouter'

    def __init__(
        self,
        api_key=None,
        model=None,
        base_url=DEFAULT_BASE_URL,
        timeout_seconds=30.0,
        max_retries=0,
        client=None,
    ):
        _validate_nonblank_string(api_key, 'AI_API_KEY')
        _validate_nonblank_string(model, 'AI_MODEL')
        normalized_base_url = _validate_base_url(base_url)
        _validate_timeout_seconds(timeout_seconds)
        _validate_max_retries(max_retries)

        self.model = model
        self.base_url = normalized_base_url
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

        if client is not None:
            self.client = client
        else:
            self.client = openai.OpenAI(
                api_key=api_key,
                timeout=timeout_seconds,
                max_retries=max_retries,
                base_url=normalized_base_url,
            )

    def generate_response(self, request: AIRequest) -> AIResponse:
        if not isinstance(request, AIRequest):
            raise InvalidAIRequestError('A valid AIRequest is required.')

        request_kwargs = {
            'model': self.model,
            'input': [
                {'role': message.role, 'content': message.content}
                for message in request.messages
            ],
        }
        if request.temperature is not None:
            request_kwargs['temperature'] = request.temperature
        if request.max_output_tokens is not None:
            request_kwargs['max_output_tokens'] = request.max_output_tokens
        if request.tools:
            request_kwargs['tools'] = [
                {
                    'type': 'function',
                    'name': tool.name,
                    'description': tool.description,
                    'parameters': tool.input_schema,
                }
                for tool in request.tools
            ]
        if request.tool_choice is not None:
            request_kwargs['tool_choice'] = request.tool_choice

        try:
            response = self.client.responses.create(**request_kwargs)
        except openai.APITimeoutError as exc:
            raise AIProviderTimeoutError() from exc
        except openai.APIConnectionError as exc:
            raise AIProviderNetworkError() from exc
        except openai.APIStatusError as exc:
            raise AIProviderError() from exc
        except openai.APIError as exc:
            raise AIProviderError() from exc

        return _normalize_response(response)


def get_configured_provider():
    """Build the AI provider from environment-backed Django settings."""
    provider_name = getattr(settings, 'AI_PROVIDER', '')
    if provider_name != 'openrouter':
        raise AIProviderNotConfiguredError(
            'AI_PROVIDER must be set to "openrouter".'
        )

    return OpenRouterProvider(
        api_key=getattr(settings, 'AI_API_KEY', ''),
        model=getattr(settings, 'AI_MODEL', ''),
        base_url=getattr(settings, 'AI_BASE_URL', DEFAULT_BASE_URL),
        timeout_seconds=getattr(settings, 'AI_TIMEOUT_SECONDS', 30.0),
        max_retries=getattr(settings, 'AI_MAX_RETRIES', 0),
    )
