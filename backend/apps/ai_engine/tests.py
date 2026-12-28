"""Tests for AUREN's AI provider integration."""

import io
import os
from types import SimpleNamespace
from unittest import skipUnless
from unittest.mock import Mock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings
import httpx2
import openai

from apps.ai_engine.exceptions import (
    AIEngineError,
    AIProviderError,
    AIProviderNetworkError,
    AIProviderNotConfiguredError,
    AIProviderTimeoutError,
    InvalidAIRequestError,
)
from apps.ai_engine.orchestrator import (
    AssistantCommandResult,
    build_ai_request,
    load_conversation_context,
    process_user_command,
)
from apps.ai_engine.prompts import AUREN_SYSTEM_PROMPT
from apps.ai_engine.providers.base import AIProvider
from apps.ai_engine.providers.configured_provider import (
    OpenRouterProvider,
    get_configured_provider,
)
from apps.ai_engine.schemas import AIMessage, AIRequest, AIResponse, AIUsage
from apps.conversations.models import Conversation, Message
from apps.conversations.services import create_message

User = get_user_model()

LIVE_PROVIDER_TESTS_ENABLED = (
    os.environ.get('RUN_AI_PROVIDER_LIVE_TESTS', '').strip().lower()
    in {'1', 'true', 'yes', 'on'}
)


def make_response(
    status='completed',
    output_text='Hello. How can I help?',
    model='nvidia/nemotron-3.5-lightning:free',
    usage=None,
):
    response = SimpleNamespace(status=status)
    if output_text is not None:
        response.output_text = output_text
    if model is not None:
        response.model = model
    if usage is not None:
        response.usage = usage
    return response


class FakeResponses:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, response=None, error=None):
        self.responses = FakeResponses(response=response, error=error)


def make_provider(client=None, **overrides):
    provider_kwargs = {
        'api_key': 'test-secret-api-key',
        'model': 'nvidia/nemotron-3.5-lightning:free',
        'client': client or FakeClient(),
    }
    provider_kwargs.update(overrides)
    return OpenRouterProvider(**provider_kwargs)


def sdk_request():
    return httpx2.Request(
        'POST',
        'https://openrouter.ai/api/v1/responses',
    )


class SchemaValidationTests(SimpleTestCase):
    def test_valid_request_normalizes_messages_to_tuple(self):
        messages = [
            AIMessage(role='system', content='You are AUREN.'),
            AIMessage(role='user', content='Hello.'),
            AIMessage(role='assistant', content='Hi there.'),
        ]
        request = AIRequest(
            messages=messages,
            temperature=0.7,
            max_output_tokens=256,
        )

        self.assertEqual(request.messages, tuple(messages))
        self.assertEqual(request.temperature, 0.7)
        self.assertEqual(request.max_output_tokens, 256)

    def test_message_content_is_preserved_without_rewriting(self):
        message = AIMessage(role='user', content='  Hello  ')

        self.assertEqual(message.content, '  Hello  ')

    def test_invalid_message_role_is_rejected(self):
        for role in ('tool', 'System', '', '   ', None, 1):
            with self.subTest(role=role):
                with self.assertRaises(InvalidAIRequestError) as context:
                    AIMessage(role=role, content='Hello.')

                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_invalid_message_content_is_rejected(self):
        for content in ('', '   ', None, 123, ['Hello.']):
            with self.subTest(content=content):
                with self.assertRaises(InvalidAIRequestError) as context:
                    AIMessage(role='user', content=content)

                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_invalid_request_messages_are_rejected(self):
        message = AIMessage(role='user', content='Hello.')
        invalid_messages = [
            [],
            (),
            'Hello.',
            {'role': 'user', 'content': 'Hello.'},
            {message},
            [{'role': 'user', 'content': 'Hello.'}],
            [message, 'Hello.'],
        ]
        for messages in invalid_messages:
            with self.subTest(messages=messages):
                with self.assertRaises(InvalidAIRequestError) as context:
                    AIRequest(messages=messages)

                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_valid_temperature_boundaries_are_accepted(self):
        message = AIMessage(role='user', content='Hello.')
        for temperature in (0, 0.0, 0.7, 2, 2.0):
            with self.subTest(temperature=temperature):
                request = AIRequest(
                    messages=[message],
                    temperature=temperature,
                )

                self.assertEqual(request.temperature, temperature)

    def test_invalid_temperature_values_are_rejected(self):
        message = AIMessage(role='user', content='Hello.')
        invalid_temperatures = (
            -0.1,
            2.1,
            float('nan'),
            float('inf'),
            float('-inf'),
            True,
            False,
            '0.7',
            [0.7],
        )
        for temperature in invalid_temperatures:
            with self.subTest(temperature=temperature):
                with self.assertRaises(InvalidAIRequestError) as context:
                    AIRequest(messages=[message], temperature=temperature)

                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_max_output_tokens_validation(self):
        message = AIMessage(role='user', content='Hello.')
        for max_output_tokens in (1, 256):
            with self.subTest(max_output_tokens=max_output_tokens):
                request = AIRequest(
                    messages=[message],
                    max_output_tokens=max_output_tokens,
                )
                self.assertEqual(
                    request.max_output_tokens,
                    max_output_tokens,
                )

        for max_output_tokens in (0, -1, True, False, 1.0, '1'):
            with self.subTest(max_output_tokens=max_output_tokens):
                with self.assertRaises(InvalidAIRequestError) as context:
                    AIRequest(
                        messages=[message],
                        max_output_tokens=max_output_tokens,
                    )
                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_ai_usage_accepts_none_and_valid_token_counts(self):
        self.assertEqual(
            AIUsage(),
            AIUsage(input_tokens=None, output_tokens=None, total_tokens=None),
        )
        usage = AIUsage(input_tokens=1, output_tokens=2, total_tokens=3)
        self.assertEqual(usage.total_tokens, 3)

    def test_ai_usage_rejects_malformed_token_counts(self):
        invalid_values = (-1, True, False, 1.5, '1')
        for token_field in (
            'input_tokens',
            'output_tokens',
            'total_tokens',
        ):
            for invalid_value in invalid_values:
                with self.subTest(
                    token_field=token_field,
                    invalid_value=invalid_value,
                ):
                    with self.assertRaises(AIProviderError) as context:
                        AIUsage(**{token_field: invalid_value})

                    self.assertEqual(
                        context.exception.code,
                        'AI_PROVIDER_ERROR',
                    )


class ProviderInterfaceTests(SimpleTestCase):
    def test_provider_interface_is_abstract(self):
        with self.assertRaises(TypeError):
            AIProvider()

    def test_concrete_provider_uses_normalized_contract(self):
        expected_response = AIResponse(
            content='Hello.',
            model='test-model',
            finish_reason='completed',
            usage=AIUsage(),
        )

        class StubProvider(AIProvider):
            provider_name = 'stub'

            def generate_response(self, request):
                self.last_request = request
                return expected_response

        provider = StubProvider()
        request = AIRequest(messages=[AIMessage(role='user', content='Hi.')])

        self.assertEqual(provider.provider_name, 'stub')
        self.assertEqual(provider.generate_response(request), expected_response)
        self.assertIs(provider.last_request, request)


class ProviderConfigurationTests(SimpleTestCase):
    @patch('apps.ai_engine.providers.configured_provider.openai.OpenAI')
    def test_constructor_builds_openrouter_client_with_defaults(
        self,
        mock_openai,
    ):
        provider = OpenRouterProvider(
            api_key='test-key',
            model='nvidia/nemotron-3.5-lightning:free',
        )

        mock_openai.assert_called_once_with(
            api_key='test-key',
            timeout=30.0,
            max_retries=0,
            base_url='https://openrouter.ai/api/v1',
        )
        self.assertEqual(provider.provider_name, 'openrouter')
        self.assertEqual(provider.model, 'nvidia/nemotron-3.5-lightning:free')
        self.assertEqual(provider.client, mock_openai.return_value)
        mock_openai.return_value.responses.create.assert_not_called()

    @patch('apps.ai_engine.providers.configured_provider.openai.OpenAI')
    def test_constructor_passes_optional_base_url_and_options(
        self,
        mock_openai,
    ):
        OpenRouterProvider(
            api_key='test-key',
            model='nvidia/nemotron-3.5-lightning:free',
            base_url='https://example.test/v1',
            timeout_seconds=12.5,
            max_retries=2,
        )

        mock_openai.assert_called_once_with(
            api_key='test-key',
            timeout=12.5,
            max_retries=2,
            base_url='https://example.test/v1',
        )

    @patch('apps.ai_engine.providers.configured_provider.openai.OpenAI')
    def test_blank_base_url_uses_openrouter_default(self, mock_openai):
        OpenRouterProvider(
            api_key='test-key',
            model='nvidia/nemotron-3.5-lightning:free',
            base_url='   ',
        )

        mock_openai.assert_called_once_with(
            api_key='test-key',
            timeout=30.0,
            max_retries=0,
            base_url='https://openrouter.ai/api/v1',
        )

    @patch('apps.ai_engine.providers.configured_provider.openai.OpenAI')
    def test_injected_client_skips_official_client_construction(
        self,
        mock_openai,
    ):
        fake_client = FakeClient()
        provider = make_provider(client=fake_client)

        mock_openai.assert_not_called()
        self.assertIs(provider.client, fake_client)

    def test_invalid_credentials_raise_configuration_error(self):
        invalid_values = (None, '', '   ', 123)
        for invalid_value in invalid_values:
            with self.subTest(field='api_key', value=invalid_value):
                with self.assertRaises(AIProviderNotConfiguredError) as context:
                    OpenRouterProvider(api_key=invalid_value, model='nvidia/nemotron-3.5-lightning:free')

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_NOT_CONFIGURED',
                )
                if isinstance(invalid_value, str) and invalid_value.strip():
                    self.assertNotIn(
                        invalid_value,
                        context.exception.message,
                    )

            with self.subTest(field='model', value=invalid_value):
                with self.assertRaises(AIProviderNotConfiguredError) as context:
                    OpenRouterProvider(api_key='test-key', model=invalid_value)

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_NOT_CONFIGURED',
                )

    def test_invalid_base_url_is_rejected(self):
        invalid_base_urls = (
            'ftp://example.test',
            'not-a-url',
            'http://',
            '://missing-scheme',
            123,
        )
        for base_url in invalid_base_urls:
            with self.subTest(base_url=base_url):
                with self.assertRaises(AIProviderNotConfiguredError) as context:
                    OpenRouterProvider(
                        api_key='test-key',
                        model='nvidia/nemotron-3.5-lightning:free',
                        base_url=base_url,
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_NOT_CONFIGURED',
                )

    def test_invalid_timeout_is_rejected(self):
        invalid_timeouts = (
            0,
            -1,
            float('nan'),
            float('inf'),
            float('-inf'),
            True,
            '30',
        )
        for timeout_seconds in invalid_timeouts:
            with self.subTest(timeout_seconds=timeout_seconds):
                with self.assertRaises(AIProviderNotConfiguredError) as context:
                    OpenRouterProvider(
                        api_key='test-key',
                        model='nvidia/nemotron-3.5-lightning:free',
                        timeout_seconds=timeout_seconds,
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_NOT_CONFIGURED',
                )

    def test_invalid_max_retries_is_rejected(self):
        invalid_retries = (-1, True, False, 1.5, '1')
        for max_retries in invalid_retries:
            with self.subTest(max_retries=max_retries):
                with self.assertRaises(AIProviderNotConfiguredError) as context:
                    OpenRouterProvider(
                        api_key='test-key',
                        model='nvidia/nemotron-3.5-lightning:free',
                        max_retries=max_retries,
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_NOT_CONFIGURED',
                )

    @override_settings(AI_PROVIDER='')
    def test_factory_rejects_blank_provider(self):
        with self.assertRaises(AIProviderNotConfiguredError) as context:
            get_configured_provider()

        self.assertEqual(
            context.exception.code,
            'AI_PROVIDER_NOT_CONFIGURED',
        )

    @override_settings(AI_PROVIDER='openai')
    def test_factory_rejects_unsupported_provider(self):
        with self.assertRaises(AIProviderNotConfiguredError) as context:
            get_configured_provider()

        self.assertEqual(
            context.exception.code,
            'AI_PROVIDER_NOT_CONFIGURED',
        )

    @override_settings(
        AI_PROVIDER='openrouter',
        AI_API_KEY='test-secret-api-key',
        AI_MODEL='nvidia/nemotron-3.5-lightning:free',
        AI_BASE_URL='',
        AI_TIMEOUT_SECONDS=30.0,
        AI_MAX_RETRIES=0,
    )
    @patch('apps.ai_engine.providers.configured_provider.openai.OpenAI')
    def test_factory_constructs_provider_from_settings(self, mock_openai):
        provider = get_configured_provider()

        self.assertIsInstance(provider, OpenRouterProvider)
        mock_openai.assert_called_once_with(
            api_key='test-secret-api-key',
            timeout=30.0,
            max_retries=0,
            base_url='https://openrouter.ai/api/v1',
        )
        mock_openai.return_value.responses.create.assert_not_called()

    @override_settings(
        AI_PROVIDER='openrouter',
        AI_API_KEY='',
        AI_MODEL='nvidia/nemotron-3.5-lightning:free',
        AI_BASE_URL='',
        AI_TIMEOUT_SECONDS=30.0,
        AI_MAX_RETRIES=0,
    )
    def test_factory_rejects_missing_api_key(self):
        with self.assertRaises(AIProviderNotConfiguredError) as context:
            get_configured_provider()

        self.assertEqual(
            context.exception.code,
            'AI_PROVIDER_NOT_CONFIGURED',
        )

    @override_settings(
        AI_PROVIDER='openrouter',
        AI_API_KEY='test-secret-api-key',
        AI_MODEL='',
        AI_BASE_URL='',
        AI_TIMEOUT_SECONDS=30.0,
        AI_MAX_RETRIES=0,
    )
    def test_factory_rejects_missing_model(self):
        with self.assertRaises(AIProviderNotConfiguredError) as context:
            get_configured_provider()

        self.assertEqual(
            context.exception.code,
            'AI_PROVIDER_NOT_CONFIGURED',
        )

    def test_factory_rejects_invalid_optional_settings(self):
        invalid_settings = [
            {'AI_BASE_URL': 'ftp://example.test'},
            {'AI_BASE_URL': 'not-a-url'},
            {'AI_TIMEOUT_SECONDS': 0},
            {'AI_TIMEOUT_SECONDS': '30'},
            {'AI_MAX_RETRIES': -1},
            {'AI_MAX_RETRIES': 1.5},
        ]
        for overrides in invalid_settings:
            with self.subTest(overrides=overrides):
                configured_settings = {
                    'AI_PROVIDER': 'openrouter',
                    'AI_API_KEY': 'test-secret-api-key',
                    'AI_MODEL': 'nvidia/nemotron-3.5-lightning:free',
                    'AI_BASE_URL': '',
                    'AI_TIMEOUT_SECONDS': 30.0,
                    'AI_MAX_RETRIES': 0,
                }
                configured_settings.update(overrides)
                with override_settings(**configured_settings):
                    with self.assertRaises(
                        AIProviderNotConfiguredError
                    ) as context:
                        get_configured_provider()

                    self.assertEqual(
                        context.exception.code,
                        'AI_PROVIDER_NOT_CONFIGURED',
                    )


class OpenRouterProviderRequestTests(SimpleTestCase):
    def test_generate_response_maps_messages_and_options(self):
        fake_client = FakeClient(
            response=make_response(
                output_text='Hello from AUREN.',
                model='nvidia/nemotron-3.5-lightning:free',
                usage=SimpleNamespace(
                    input_tokens=12,
                    output_tokens=8,
                    total_tokens=20,
                ),
            )
        )
        provider = make_provider(client=fake_client, model='nvidia/nemotron-3.5-lightning:free')
        request = AIRequest(
            messages=[
                AIMessage(role='system', content='You are AUREN.'),
                AIMessage(role='user', content='Hello.'),
                AIMessage(role='assistant', content='Hi.'),
                AIMessage(role='user', content='How are you?'),
            ],
            temperature=0.7,
            max_output_tokens=256,
        )

        response = provider.generate_response(request)

        self.assertEqual(
            fake_client.responses.calls,
            [
                {
                    'model': 'nvidia/nemotron-3.5-lightning:free',
                    'input': [
                        {'role': 'system', 'content': 'You are AUREN.'},
                        {'role': 'user', 'content': 'Hello.'},
                        {'role': 'assistant', 'content': 'Hi.'},
                        {'role': 'user', 'content': 'How are you?'},
                    ],
                    'temperature': 0.7,
                    'max_output_tokens': 256,
                }
            ],
        )
        self.assertEqual(
            response,
            AIResponse(
                content='Hello from AUREN.',
                model='nvidia/nemotron-3.5-lightning:free',
                finish_reason='completed',
                usage=AIUsage(
                    input_tokens=12,
                    output_tokens=8,
                    total_tokens=20,
                ),
            ),
        )

    def test_generate_response_omits_unset_options_and_absent_usage(self):
        fake_client = FakeClient(
            response=SimpleNamespace(
                status='completed',
                output_text='Hello.',
                model='nvidia/nemotron-3.5-lightning:free',
            )
        )
        provider = make_provider(client=fake_client)
        request = AIRequest(
            messages=[AIMessage(role='user', content='Hello.')]
        )

        response = provider.generate_response(request)

        self.assertEqual(
            fake_client.responses.calls,
            [
                {
                    'model': 'nvidia/nemotron-3.5-lightning:free',
                    'input': [{'role': 'user', 'content': 'Hello.'}],
                }
            ],
        )
        self.assertEqual(response.usage, AIUsage())
        self.assertEqual(response.finish_reason, 'completed')

    def test_generate_response_preserves_response_content(self):
        fake_client = FakeClient(
            response=make_response(output_text='  Hello.  ')
        )
        provider = make_provider(client=fake_client)

        response = provider.generate_response(
            AIRequest(messages=[AIMessage(role='user', content='Hello.')])
        )

        self.assertEqual(response.content, '  Hello.  ')

    def test_partial_usage_leaves_missing_counts_as_none(self):
        fake_client = FakeClient(
            response=make_response(
                usage=SimpleNamespace(input_tokens=5),
            )
        )
        provider = make_provider(client=fake_client)

        response = provider.generate_response(
            AIRequest(messages=[AIMessage(role='user', content='Hello.')])
        )

        self.assertEqual(
            response.usage,
            AIUsage(input_tokens=5, output_tokens=None, total_tokens=None),
        )

    def test_generate_response_requires_ai_request(self):
        provider = make_provider()

        for invalid_request in (
            None,
            'Hello.',
            {'messages': []},
            AIMessage(role='user', content='Hello.'),
        ):
            with self.subTest(invalid_request=invalid_request):
                with self.assertRaises(InvalidAIRequestError) as context:
                    provider.generate_response(invalid_request)

                self.assertEqual(context.exception.code, 'INVALID_AI_REQUEST')

    def test_non_completed_response_status_is_rejected(self):
        for status in ('incomplete', 'failed', 'cancelled', None):
            with self.subTest(status=status):
                fake_client = FakeClient(response=make_response(status=status))
                provider = make_provider(client=fake_client)

                with self.assertRaises(AIProviderError) as context:
                    provider.generate_response(
                        AIRequest(
                            messages=[
                                AIMessage(role='user', content='Hello.')
                            ]
                        )
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_ERROR',
                )

    def test_empty_or_malformed_content_is_rejected(self):
        for output_text in ('', '   ', None, 123):
            with self.subTest(output_text=output_text):
                fake_client = FakeClient(
                    response=make_response(output_text=output_text)
                )
                provider = make_provider(client=fake_client)

                with self.assertRaises(AIProviderError) as context:
                    provider.generate_response(
                        AIRequest(
                            messages=[
                                AIMessage(role='user', content='Hello.')
                            ]
                        )
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_ERROR',
                )

    def test_missing_or_malformed_model_is_rejected(self):
        for model in ('', '   ', None, 123):
            with self.subTest(model=model):
                fake_client = FakeClient(
                    response=make_response(model=model)
                )
                provider = make_provider(client=fake_client)

                with self.assertRaises(AIProviderError) as context:
                    provider.generate_response(
                        AIRequest(
                            messages=[
                                AIMessage(role='user', content='Hello.')
                            ]
                        )
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_ERROR',
                )

    def test_malformed_usage_is_rejected(self):
        invalid_usages = [
            SimpleNamespace(input_tokens=-1),
            SimpleNamespace(output_tokens='5'),
            SimpleNamespace(total_tokens=True),
            SimpleNamespace(input_tokens=1.5),
            {'input_tokens': -1},
        ]
        for usage in invalid_usages:
            with self.subTest(usage=usage):
                fake_client = FakeClient(
                    response=make_response(usage=usage)
                )
                provider = make_provider(client=fake_client)

                with self.assertRaises(AIProviderError) as context:
                    provider.generate_response(
                        AIRequest(
                            messages=[
                                AIMessage(role='user', content='Hello.')
                            ]
                        )
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_ERROR',
                )

    def test_timeout_maps_to_operation_timeout_with_safe_message(self):
        original_error = openai.APITimeoutError(request=sdk_request())
        fake_client = FakeClient(error=original_error)
        provider = make_provider(
            client=fake_client,
            api_key='sk-super-secret-key',
        )

        with self.assertRaises(AIProviderTimeoutError) as context:
            provider.generate_response(
                AIRequest(
                    messages=[
                        AIMessage(
                            role='user',
                            content='private user message',
                        )
                    ]
                )
            )

        self.assertEqual(context.exception.code, 'OPERATION_TIMEOUT')
        self.assertIs(context.exception.__cause__, original_error)
        self.assertNotIn('sk-super-secret-key', context.exception.message)
        self.assertNotIn('private user message', context.exception.message)

    def test_connection_error_maps_to_network_unavailable(self):
        original_error = openai.APIConnectionError(request=sdk_request())
        fake_client = FakeClient(error=original_error)
        provider = make_provider(client=fake_client)

        with self.assertRaises(AIProviderNetworkError) as context:
            provider.generate_response(
                AIRequest(
                    messages=[AIMessage(role='user', content='Hello.')]
                )
            )

        self.assertEqual(context.exception.code, 'NETWORK_UNAVAILABLE')
        self.assertIs(context.exception.__cause__, original_error)

    def test_status_error_maps_to_provider_error_with_safe_message(self):
        request = sdk_request()
        original_error = openai.APIStatusError(
            'rate limit raw provider body',
            response=httpx2.Response(429, request=request),
            body={'error': {'message': 'raw provider body'}},
        )
        fake_client = FakeClient(error=original_error)
        provider = make_provider(
            client=fake_client,
            api_key='sk-super-secret-key',
        )

        with self.assertRaises(AIProviderError) as context:
            provider.generate_response(
                AIRequest(
                    messages=[
                        AIMessage(
                            role='user',
                            content='private user message',
                        )
                    ]
                )
            )

        self.assertEqual(context.exception.code, 'AI_PROVIDER_ERROR')
        self.assertIs(context.exception.__cause__, original_error)
        self.assertNotIn('sk-super-secret-key', context.exception.message)
        self.assertNotIn('private user message', context.exception.message)
        self.assertNotIn('raw provider body', context.exception.message)

    def test_generic_api_error_maps_to_provider_error(self):
        original_error = openai.APIError(
            'provider failure',
            request=sdk_request(),
            body={'error': {'message': 'raw provider body'}},
        )
        fake_client = FakeClient(error=original_error)
        provider = make_provider(client=fake_client)

        with self.assertRaises(AIProviderError) as context:
            provider.generate_response(
                AIRequest(
                    messages=[AIMessage(role='user', content='Hello.')]
                )
            )

        self.assertEqual(context.exception.code, 'AI_PROVIDER_ERROR')
        self.assertIs(context.exception.__cause__, original_error)
        self.assertNotIn('provider failure', context.exception.message)


class AIProviderSmokeCommandTests(SimpleTestCase):
    @patch(
        'apps.ai_engine.management.commands.ai_provider_smoke.get_configured_provider'
    )
    def test_command_requires_message_option(self, mock_get_provider):
        with self.assertRaises(CommandError):
            call_command('ai_provider_smoke')

        mock_get_provider.assert_not_called()

    @patch(
        'apps.ai_engine.management.commands.ai_provider_smoke.get_configured_provider'
    )
    def test_command_rejects_blank_message(self, mock_get_provider):
        with self.assertRaises(CommandError):
            call_command('ai_provider_smoke', message='   ')

        mock_get_provider.assert_not_called()

    @patch(
        'apps.ai_engine.management.commands.ai_provider_smoke.get_configured_provider'
    )
    def test_command_writes_normalized_response_content_only(
        self,
        mock_get_provider,
    ):
        fake_provider = Mock()
        fake_provider.generate_response.return_value = AIResponse(
            content='Hello from AUREN.',
            model='nvidia/nemotron-3.5-lightning:free',
            finish_reason='completed',
            usage=AIUsage(),
        )
        mock_get_provider.return_value = fake_provider
        stdout = io.StringIO()

        call_command(
            'ai_provider_smoke',
            message='Hello from the command.',
            stdout=stdout,
        )

        self.assertEqual(stdout.getvalue().strip(), 'Hello from AUREN.')
        fake_provider.generate_response.assert_called_once()
        request = fake_provider.generate_response.call_args.args[0]
        self.assertIsInstance(request, AIRequest)
        self.assertEqual(
            request.messages,
            (
                AIMessage(
                    role='user',
                    content='Hello from the command.',
                ),
            ),
        )

    @patch(
        'apps.ai_engine.management.commands.ai_provider_smoke.get_configured_provider'
    )
    def test_command_converts_ai_engine_errors_to_safe_command_error(
        self,
        mock_get_provider,
    ):
        errors = [
            AIProviderNotConfiguredError(),
            InvalidAIRequestError(),
            AIProviderError(),
            AIProviderNetworkError(),
            AIProviderTimeoutError(),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                fake_provider = Mock()
                fake_provider.generate_response.side_effect = error
                mock_get_provider.return_value = fake_provider

                with self.assertRaises(CommandError) as context:
                    call_command('ai_provider_smoke', message='Hello.')

                self.assertEqual(str(context.exception), error.message)
                self.assertIsInstance(error, AIEngineError)
                self.assertNotIn('test-secret-api-key', str(context.exception))

    @patch(
        'apps.ai_engine.management.commands.ai_provider_smoke.get_configured_provider'
    )
    def test_command_propagates_configuration_errors_as_command_error(
        self,
        mock_get_provider,
    ):
        mock_get_provider.side_effect = AIProviderNotConfiguredError(
            'AI_PROVIDER must be set to "openrouter".'
        )

        with self.assertRaises(CommandError) as context:
            call_command('ai_provider_smoke', message='Hello.')

        self.assertEqual(
            str(context.exception),
            'AI_PROVIDER must be set to "openrouter".',
        )


class LiveAIProviderTests(SimpleTestCase):
    @skipUnless(
        LIVE_PROVIDER_TESTS_ENABLED,
        'Live AI provider tests are disabled. Set RUN_AI_PROVIDER_LIVE_TESTS=1 to enable.',
    )
    def test_live_openrouter_responses_api_smoke(self):
        provider_name = getattr(settings, 'AI_PROVIDER', '')
        api_key = getattr(settings, 'AI_API_KEY', '')
        model = getattr(settings, 'AI_MODEL', '')
        credentials_configured = (
            provider_name == 'openrouter'
            and isinstance(api_key, str)
            and bool(api_key.strip())
            and isinstance(model, str)
            and bool(model.strip())
        )
        if not credentials_configured:
            self.skipTest(
                'Live AI provider tests require AI_PROVIDER=openrouter, AI_API_KEY, and AI_MODEL.'
            )

        provider = get_configured_provider()
        request = AIRequest(
            messages=[
                AIMessage(
                    role='user',
                    content='Reply with the single word OK.',
                )
            ]
        )
        response = provider.generate_response(request)

        self.assertIsInstance(response, AIResponse)
        self.assertTrue(response.content.strip())
        self.assertTrue(response.model.strip())
        self.assertEqual(response.finish_reason, 'completed')
        self.assertIsInstance(response.usage, AIUsage)


class FakeProvider(AIProvider):
    provider_name = 'fake'

    def __init__(
        self,
        *,
        content='Hello. How can I help?',
        error=None,
        response=None,
        on_generate=None,
    ):
        self.content = content
        self.error = error
        self.response = response
        self.on_generate = on_generate
        self.requests = []

    def generate_response(self, request):
        self.requests.append(request)
        if self.on_generate is not None:
            self.on_generate(request)
        if self.error is not None:
            raise self.error
        if self.response is not None:
            return self.response
        return AIResponse(
            content=self.content,
            model='nvidia/nemotron-3.5-lightning:free',
            finish_reason='completed',
            usage=AIUsage(input_tokens=10, output_tokens=5, total_tokens=15),
        )


class PromptTests(SimpleTestCase):
    def test_system_prompt_is_a_static_nonblank_string(self):
        self.assertIsInstance(AUREN_SYSTEM_PROMPT, str)
        self.assertTrue(AUREN_SYSTEM_PROMPT.strip())
        self.assertIn('AUREN', AUREN_SYSTEM_PROMPT)


class OrchestratorContextTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='orchestrator-context-user',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.conversation = Conversation.objects.create(
            owner=cls.user,
            title='Context conversation',
        )
        cls.other_conversation = Conversation.objects.create(
            owner=cls.user,
            title='Other conversation',
        )

    def test_context_includes_only_user_and_assistant_messages_in_order(self):
        create_message(
            self.conversation,
            content='First user message',
            role=Message.Role.USER,
        )
        create_message(
            self.conversation,
            content='Stored system message',
            role=Message.Role.SYSTEM,
        )
        create_message(
            self.conversation,
            content='Assistant reply',
            role=Message.Role.ASSISTANT,
        )
        create_message(
            self.conversation,
            content='Latest user message',
            role=Message.Role.USER,
        )
        create_message(
            self.other_conversation,
            content='Other conversation message',
            role=Message.Role.USER,
        )

        context = load_conversation_context(self.conversation)

        self.assertEqual(
            context,
            [
                AIMessage(role='user', content='First user message'),
                AIMessage(role='assistant', content='Assistant reply'),
                AIMessage(role='user', content='Latest user message'),
            ],
        )

    def test_context_limit_uses_newest_messages_from_settings_or_argument(self):
        self.assertEqual(settings.AI_CONTEXT_MAX_MESSAGES, 20)
        created = []
        for index in range(25):
            role = (
                Message.Role.USER
                if index % 2 == 0
                else Message.Role.ASSISTANT
            )
            created.append(
                create_message(
                    self.conversation,
                    content=f'History {index}',
                    role=role,
                )
            )

        default_context = load_conversation_context(self.conversation)
        expected_default = [
            AIMessage(role=message.role, content=message.content)
            for message in created[-20:]
        ]
        self.assertEqual(default_context, expected_default)

        with override_settings(AI_CONTEXT_MAX_MESSAGES=2):
            setting_context = load_conversation_context(self.conversation)
        self.assertEqual(
            setting_context,
            [
                AIMessage(
                    role=created[-2].role,
                    content=created[-2].content,
                ),
                AIMessage(
                    role=created[-1].role,
                    content=created[-1].content,
                ),
            ],
        )

        argument_context = load_conversation_context(
            self.conversation,
            max_messages=3,
        )
        self.assertEqual(
            argument_context,
            [
                AIMessage(role=message.role, content=message.content)
                for message in created[-3:]
            ],
        )

    def test_stored_system_messages_do_not_count_toward_context_limit(self):
        create_message(
            self.conversation,
            content='Eligible user one',
            role=Message.Role.USER,
        )
        create_message(
            self.conversation,
            content='Eligible user two',
            role=Message.Role.USER,
        )
        create_message(
            self.conversation,
            content='Stored system message',
            role=Message.Role.SYSTEM,
        )
        create_message(
            self.conversation,
            content='Eligible assistant',
            role=Message.Role.ASSISTANT,
        )

        context = load_conversation_context(
            self.conversation,
            max_messages=2,
        )

        self.assertEqual(
            context,
            [
                AIMessage(role='user', content='Eligible user two'),
                AIMessage(
                    role='assistant',
                    content='Eligible assistant',
                ),
            ],
        )

    def test_invalid_context_limits_raise_ai_engine_error(self):
        for value in (0, -1, True, False, 1.5, '3'):
            with self.subTest(source='argument', value=value):
                with self.assertRaises(AIEngineError) as context:
                    load_conversation_context(
                        self.conversation,
                        max_messages=value,
                    )

                self.assertEqual(context.exception.code, 'AI_ENGINE_ERROR')
                self.assertEqual(
                    context.exception.message,
                    'AI_CONTEXT_MAX_MESSAGES must be a positive integer.',
                )

        for value in (0, -1, True, False, 1.5, '3', None):
            with self.subTest(source='setting', value=value):
                with override_settings(AI_CONTEXT_MAX_MESSAGES=value):
                    with self.assertRaises(AIEngineError) as context:
                        load_conversation_context(self.conversation)

                self.assertEqual(context.exception.code, 'AI_ENGINE_ERROR')
                self.assertEqual(
                    context.exception.message,
                    'AI_CONTEXT_MAX_MESSAGES must be a positive integer.',
                )

    def test_build_ai_request_prepends_single_static_system_message(self):
        create_message(
            self.conversation,
            content='Stored context',
            role=Message.Role.SYSTEM,
        )
        create_message(
            self.conversation,
            content='Hello AUREN',
            role=Message.Role.USER,
        )

        request = build_ai_request(self.conversation)

        self.assertEqual(
            request.messages,
            (
                AIMessage(
                    role='system',
                    content=AUREN_SYSTEM_PROMPT,
                ),
                AIMessage(role='user', content='Hello AUREN'),
            ),
        )
        self.assertEqual(
            sum(
                1
                for message in request.messages
                if message.role == 'system'
            ),
            1,
        )
        self.assertIsNone(request.temperature)
        self.assertIsNone(request.max_output_tokens)
        self.assertEqual(
            set(AIRequest.__dataclass_fields__.keys()),
            {'messages', 'temperature', 'max_output_tokens'},
        )
        self.assertFalse(hasattr(request, 'tools'))


class OrchestratorCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='orchestrator-user',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-orchestrator-user',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def test_creates_conversation_and_persists_messages_on_success(self):
        provider = FakeProvider(content='Hello. How can I help?')

        result = process_user_command(
            self.user,
            message='Hello AUREN',
            provider=provider,
        )

        self.assertIsInstance(result, AssistantCommandResult)
        conversation = result.conversation
        self.assertEqual(conversation.owner, self.user)
        self.assertEqual(conversation.title, '')
        self.assertEqual(
            Conversation.objects.filter(owner=self.user).count(),
            1,
        )

        messages = list(
            conversation.messages.order_by('created_at', 'id')
        )
        self.assertEqual(
            [message.role for message in messages],
            ['user', 'assistant'],
        )
        self.assertEqual(
            [message.content for message in messages],
            ['Hello AUREN', 'Hello. How can I help?'],
        )
        self.assertEqual(result.user_message.pk, messages[0].pk)
        self.assertEqual(result.assistant_message.pk, messages[1].pk)

        stored_conversation = Conversation.objects.get(pk=conversation.pk)
        self.assertEqual(
            result.conversation.updated_at,
            stored_conversation.updated_at,
        )

        self.assertEqual(len(provider.requests), 1)
        request = provider.requests[0]
        self.assertEqual(
            request.messages,
            (
                AIMessage(
                    role='system',
                    content=AUREN_SYSTEM_PROMPT,
                ),
                AIMessage(role='user', content='Hello AUREN'),
            ),
        )
        self.assertIsNone(request.temperature)
        self.assertIsNone(request.max_output_tokens)
        self.assertFalse(hasattr(request, 'tools'))

    def test_reuses_owned_conversation_and_includes_history(self):
        conversation = Conversation.objects.create(
            owner=self.user,
            title='Existing conversation',
        )
        create_message(
            conversation,
            content='Earlier user message',
            role=Message.Role.USER,
        )
        create_message(
            conversation,
            content='Earlier assistant reply',
            role=Message.Role.ASSISTANT,
        )
        create_message(
            conversation,
            content='Stored system context',
            role=Message.Role.SYSTEM,
        )
        other_conversation = Conversation.objects.create(
            owner=self.user,
            title='Other conversation',
        )
        create_message(
            other_conversation,
            content='Other conversation message',
            role=Message.Role.USER,
        )
        provider = FakeProvider(content='Fresh reply')

        result = process_user_command(
            self.user,
            message='New command',
            conversation_id=conversation.id,
            provider=provider,
        )

        self.assertEqual(result.conversation.pk, conversation.id)
        self.assertEqual(
            [message.role for message in result.conversation.messages.all()],
            ['user', 'assistant', 'system', 'user', 'assistant'],
        )
        self.assertEqual(
            provider.requests[0].messages,
            (
                AIMessage(
                    role='system',
                    content=AUREN_SYSTEM_PROMPT,
                ),
                AIMessage(
                    role='user',
                    content='Earlier user message',
                ),
                AIMessage(
                    role='assistant',
                    content='Earlier assistant reply',
                ),
                AIMessage(role='user', content='New command'),
            ),
        )

    def test_preserves_message_content_without_trimming(self):
        message = '  Hello   AUREN.\nSecond line.  '
        provider = FakeProvider()

        result = process_user_command(
            self.user,
            message=message,
            provider=provider,
        )

        self.assertEqual(result.user_message.content, message)
        self.assertEqual(
            Message.objects.get(pk=result.user_message.pk).content,
            message,
        )
        self.assertEqual(
            provider.requests[0].messages[-1],
            AIMessage(role='user', content=message),
        )

    def test_missing_or_foreign_conversation_raises_without_persistence(self):
        other_conversation = Conversation.objects.create(
            owner=self.other_user,
            title='Foreign conversation',
        )
        create_message(
            other_conversation,
            content='Foreign message',
            role=Message.Role.USER,
        )
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()

        for conversation_id in (other_conversation.id, 999999):
            with self.subTest(conversation_id=conversation_id):
                with self.assertRaises(Conversation.DoesNotExist):
                    process_user_command(
                        self.user,
                        message='Hello',
                        conversation_id=conversation_id,
                        provider=provider,
                    )

                self.assertEqual(
                    Conversation.objects.count(),
                    conversation_count,
                )
                self.assertEqual(Message.objects.count(), message_count)
                self.assertEqual(provider.requests, [])

    def test_user_message_is_persisted_before_provider_invocation(self):
        conversation = Conversation.objects.create(
            owner=self.user,
            title='Order check',
        )
        observed = {}

        def inspect_state(_request):
            messages = list(
                Message.objects.filter(conversation=conversation).order_by(
                    'created_at',
                    'id',
                )
            )
            observed['roles'] = [message.role for message in messages]
            observed['contents'] = [message.content for message in messages]

        provider = FakeProvider(on_generate=inspect_state)

        process_user_command(
            self.user,
            message='Persist me first',
            conversation_id=conversation.id,
            provider=provider,
        )

        self.assertEqual(
            observed,
            {
                'roles': ['user'],
                'contents': ['Persist me first'],
            },
        )
        self.assertEqual(
            [
                message.role
                for message in conversation.messages.order_by(
                    'created_at',
                    'id',
                )
            ],
            ['user', 'assistant'],
        )

    def test_provider_failures_keep_user_message_and_do_not_retry(self):
        errors = [
            AIProviderNotConfiguredError(),
            InvalidAIRequestError(),
            AIProviderError(),
            AIProviderNetworkError(),
            AIProviderTimeoutError(),
            AIEngineError(),
        ]

        for index, error in enumerate(errors):
            with self.subTest(error=type(error).__name__):
                conversation_count = Conversation.objects.count()
                message_count = Message.objects.count()
                provider = FakeProvider(error=error)
                message = f'Failed command {index}'

                with self.assertRaises(type(error)) as context:
                    process_user_command(
                        self.user,
                        message=message,
                        provider=provider,
                    )

                self.assertIs(context.exception, error)
                self.assertEqual(context.exception.code, error.code)
                self.assertEqual(context.exception.message, error.message)
                self.assertEqual(len(provider.requests), 1)
                self.assertEqual(
                    Conversation.objects.count(),
                    conversation_count + 1,
                )
                self.assertEqual(
                    Message.objects.count(),
                    message_count + 1,
                )
                conversation = (
                    Conversation.objects.filter(owner=self.user)
                    .order_by('-id')
                    .first()
                )
                messages = list(conversation.messages.all())
                self.assertEqual(len(messages), 1)
                self.assertEqual(messages[0].role, Message.Role.USER)
                self.assertEqual(messages[0].content, message)

    def test_provider_failure_on_existing_conversation_keeps_only_user_message(self):
        conversation = Conversation.objects.create(
            owner=self.user,
            title='Existing failure',
        )
        create_message(
            conversation,
            content='Previous user message',
            role=Message.Role.USER,
        )
        provider = FakeProvider(error=AIProviderError())

        with self.assertRaises(AIProviderError):
            process_user_command(
                self.user,
                message='Failing command',
                conversation_id=conversation.id,
                provider=provider,
            )

        messages = list(
            Message.objects.filter(conversation=conversation).order_by(
                'created_at',
                'id',
            )
        )
        self.assertEqual(
            [(message.role, message.content) for message in messages],
            [
                ('user', 'Previous user message'),
                ('user', 'Failing command'),
            ],
        )
        self.assertEqual(len(provider.requests), 1)

    def test_provider_factory_failure_happens_after_user_message_persistence(self):
        calls = {'count': 0}

        def failing_factory():
            calls['count'] += 1
            self.assertTrue(
                Message.objects.filter(
                    role=Message.Role.USER,
                    content='Persist before factory',
                ).exists()
            )
            raise AIProviderNotConfiguredError(
                'AI_PROVIDER must be set to "openrouter".'
            )

        with patch(
            'apps.ai_engine.orchestrator.get_configured_provider',
            side_effect=failing_factory,
        ):
            with self.assertRaises(
                AIProviderNotConfiguredError
            ) as context:
                process_user_command(
                    self.user,
                    message='Persist before factory',
                )

        self.assertEqual(calls['count'], 1)
        self.assertEqual(
            context.exception.message,
            'AI_PROVIDER must be set to "openrouter".',
        )
        user_message = Message.objects.get(
            role=Message.Role.USER,
            content='Persist before factory',
        )
        self.assertEqual(
            list(user_message.conversation.messages.values_list('role', flat=True)),
            ['user'],
        )

    def test_malformed_provider_response_raises_without_assistant_message(self):
        responses = [
            object(),
            SimpleNamespace(content='Unvalidated response'),
            AIResponse(
                content='   ',
                model='test-model',
                finish_reason='completed',
                usage=AIUsage(),
            ),
        ]

        for index, response in enumerate(responses):
            with self.subTest(index=index):
                message = f'Malformed response command {index}'
                provider = FakeProvider(response=response)

                with self.assertRaises(AIProviderError) as context:
                    process_user_command(
                        self.user,
                        message=message,
                        provider=provider,
                    )

                self.assertEqual(
                    context.exception.code,
                    'AI_PROVIDER_ERROR',
                )
                user_message = Message.objects.get(
                    role=Message.Role.USER,
                    content=message,
                )
                self.assertEqual(
                    list(
                        user_message.conversation.messages.values_list(
                            'role',
                            flat=True,
                        )
                    ),
                    ['user'],
                )

    def test_invalid_inputs_are_rejected_before_persistence(self):
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()

        for invalid_user in (None, AnonymousUser()):
            with self.subTest(invalid_user=invalid_user):
                with self.assertRaises(InvalidAIRequestError):
                    process_user_command(
                        invalid_user,
                        message='Hello',
                        provider=provider,
                    )

        for invalid_message in ('', '   ', '\n\t ', None, 123, ['Hello']):
            with self.subTest(invalid_message=invalid_message):
                with self.assertRaises(InvalidAIRequestError):
                    process_user_command(
                        self.user,
                        message=invalid_message,
                        provider=provider,
                    )

        for invalid_id in (0, -1, True, False, '1', 1.5):
            with self.subTest(invalid_id=invalid_id):
                with self.assertRaises(InvalidAIRequestError):
                    process_user_command(
                        self.user,
                        message='Hello',
                        conversation_id=invalid_id,
                        provider=provider,
                    )

        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)
        self.assertEqual(provider.requests, [])

    def test_injected_provider_skips_factory(self):
        provider = FakeProvider()
        with patch(
            'apps.ai_engine.orchestrator.get_configured_provider'
        ) as mock_factory:
            result = process_user_command(
                self.user,
                message='Hello AUREN',
                provider=provider,
            )

        mock_factory.assert_not_called()
        self.assertIsInstance(result, AssistantCommandResult)

    def test_configured_provider_factory_is_used_when_not_injected(self):
        provider = FakeProvider(content='Factory response')
        with patch(
            'apps.ai_engine.orchestrator.get_configured_provider',
            return_value=provider,
        ) as mock_factory:
            result = process_user_command(
                self.user,
                message='Hello AUREN',
            )

        mock_factory.assert_called_once_with()
        self.assertEqual(
            result.assistant_message.content,
            'Factory response',
        )
        self.assertEqual(len(provider.requests), 1)
