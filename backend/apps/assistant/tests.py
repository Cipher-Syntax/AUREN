"""API tests for AUREN assistant command orchestration."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.ai_engine.exceptions import (
    AIEngineError,
    AIProviderError,
    AIProviderNetworkError,
    AIProviderNotConfiguredError,
    AIProviderTimeoutError,
    InvalidAIRequestError,
)
from apps.ai_engine.prompts import AUREN_SYSTEM_PROMPT
from apps.ai_engine.providers.base import AIProvider
from apps.ai_engine.schemas import (
    AIMessage,
    AIResponse,
    AIToolCall,
    AIUsage,
)
from apps.conversations.models import Conversation, Message
from apps.conversations.serializers import (
    ConversationSerializer,
    MessageSerializer,
)
from apps.devices.models import Device, DeviceCapability
from apps.tools.exceptions import (
    AuthenticationRequiredError,
    InvalidToolArgumentsError,
    ToolAuthorizationError,
    ToolCapabilityUnavailableError,
    ToolNotFoundError,
    ToolRegistryError,
)

User = get_user_model()

COMMAND_URL = '/api/v1/assistant/command/'
PROVIDER_FACTORY_PATCH = (
    'apps.ai_engine.orchestrator.get_configured_provider'
)
FORBIDDEN_ERROR_STRINGS = (
    'errors',
    'detail',
    'traceback',
    'exception',
    'api_key',
    'password',
    'token',
    'raw provider body',
)
FORBIDDEN_METADATA_STRINGS = (
    'required_capabilities',
    'permission_requirements',
    'expected_result',
    'capabilities',
    'nvidia/nemotron-3.5-lightning:free',
    'finish_reason',
    'input_tokens',
)


class FakeProvider(AIProvider):
    provider_name = 'fake'

    def __init__(
        self,
        *,
        content='Hello. How can I help?',
        error=None,
        response=None,
    ):
        self.content = content
        self.error = error
        self.response = response
        self.requests = []

    def generate_response(self, request):
        self.requests.append(request)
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


class AssistantCommandAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='assistant-owner',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-assistant-owner',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def create_conversation(self, owner=None, title='Conversation'):
        return Conversation.objects.create(
            owner=owner or self.user,
            title=title,
        )

    def create_message(
        self,
        conversation,
        content='Message',
        role=Message.Role.USER,
    ):
        return Message.objects.create(
            conversation=conversation,
            role=role,
            content=content,
        )

    def assert_success_envelope(self, response, status_code):
        self.assertEqual(response.status_code, status_code)
        self.assertTrue(response.data['success'])
        self.assertEqual(
            set(response.data.keys()),
            {'success', 'data', 'message'},
        )

    def assert_error_envelope(self, response, status_code, code=None):
        self.assertEqual(response.status_code, status_code)
        self.assertFalse(response.data['success'])
        self.assertEqual(set(response.data.keys()), {'success', 'error'})
        self.assertEqual(
            set(response.data['error'].keys()),
            {'code', 'message'},
        )
        if code is not None:
            self.assertEqual(response.data['error']['code'], code)

    def test_command_requires_authentication(self):
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()

        with patch(PROVIDER_FACTORY_PATCH) as mock_factory:
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Hello AUREN'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_401_UNAUTHORIZED,
            code='AUTHENTICATION_REQUIRED',
        )
        mock_factory.assert_not_called()
        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)

    def test_only_command_assistant_route_exists(self):
        self.authenticate()

        for path in (
            '/api/v1/assistant/confirm/',
            '/api/v1/assistant/settings/',
            '/api/v1/assistant/history/',
        ):
            with self.subTest(path=path):
                response = self.client.post(path, {}, format='json')
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
                payload = response.json()
                self.assertFalse(payload['success'])
                self.assertEqual(
                    set(payload.keys()),
                    {'success', 'error'},
                )
                self.assertEqual(
                    set(payload['error'].keys()),
                    {'code', 'message'},
                )
                self.assertEqual(payload['error']['code'], 'NOT_FOUND')

        get_response = self.client.get(COMMAND_URL)
        self.assert_error_envelope(
            get_response,
            status.HTTP_405_METHOD_NOT_ALLOWED,
            code='METHOD_NOT_ALLOWED',
        )

    def test_command_rejects_invalid_input_without_persistence(self):
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()
        invalid_payloads = [
            {},
            {'message': ''},
            {'message': '   '},
            {'message': '\n\t '},
            {'message': None},
            {'message': 123},
            {'message': 1.5},
            {'message': True},
            {'message': ['Hello']},
            {'message': {'text': 'Hello'}},
            {'message': 'Hello', 'conversation_id': 0},
            {'message': 'Hello', 'conversation_id': -1},
            {'message': 'Hello', 'conversation_id': '1'},
            {'message': 'Hello', 'conversation_id': 1.0},
            {'message': 'Hello', 'conversation_id': True},
            {'message': 'Hello', 'conversation_id': False},
            {'message': 'Hello', 'conversation_id': None},
            {'message': 'Hello', 'conversation_id': 'abc'},
            {'message': 'Hello', 'unexpected': 'value'},
            {'message': 'Hello', 'owner': self.user.id},
            {'message': 'Hello', 'user': self.user.id},
            {'message': 'Hello', 'role': 'assistant'},
            {'message': 'Hello', 'conversation': 1},
            {'message': 'Hello', 'id': 1},
        ]
        self.authenticate()

        with patch(
            PROVIDER_FACTORY_PATCH,
            return_value=provider,
        ) as mock_factory:
            for payload in invalid_payloads:
                with self.subTest(payload=payload):
                    response = self.client.post(
                        COMMAND_URL,
                        payload,
                        format='json',
                    )
                    self.assert_error_envelope(
                        response,
                        status.HTTP_400_BAD_REQUEST,
                        code='VALIDATION_ERROR',
                    )

        mock_factory.assert_not_called()
        self.assertEqual(provider.requests, [])
        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)

    def test_command_without_conversation_id_creates_conversation_on_success(self):
        provider = FakeProvider(content='Hello. How can I help?')
        self.authenticate()

        with patch(
            PROVIDER_FACTORY_PATCH,
            return_value=provider,
        ) as mock_factory:
            response = self.client.post(
                COMMAND_URL,
                {'message': '  Hello AUREN  '},
                format='json',
            )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data['message'],
            'Assistant response generated successfully.',
        )
        data = response.data['data']
        self.assertEqual(
            set(data.keys()),
            {
                'conversation',
                'user_message',
                'assistant_message',
                'tool_requests',
            },
        )
        self.assertEqual(data['tool_requests'], [])

        conversation_data = data['conversation']
        self.assertEqual(
            set(conversation_data.keys()),
            {'id', 'title', 'created_at', 'updated_at'},
        )
        self.assertEqual(conversation_data['title'], '')

        user_message_data = data['user_message']
        assistant_message_data = data['assistant_message']
        for message_data in (user_message_data, assistant_message_data):
            self.assertEqual(
                set(message_data.keys()),
                {'id', 'role', 'content', 'created_at', 'updated_at'},
            )
        self.assertEqual(user_message_data['role'], 'user')
        self.assertEqual(user_message_data['content'], '  Hello AUREN  ')
        self.assertEqual(assistant_message_data['role'], 'assistant')
        self.assertEqual(
            assistant_message_data['content'],
            'Hello. How can I help?',
        )
        for forbidden in FORBIDDEN_METADATA_STRINGS:
            self.assertNotIn(forbidden, str(response.data))

        conversation = Conversation.objects.get(pk=conversation_data['id'])
        self.assertEqual(conversation.owner, self.user)
        messages = list(conversation.messages.order_by('created_at', 'id'))
        self.assertEqual(
            [message.role for message in messages],
            ['user', 'assistant'],
        )
        self.assertEqual(
            [message.content for message in messages],
            ['  Hello AUREN  ', 'Hello. How can I help?'],
        )
        self.assertEqual(user_message_data['id'], messages[0].id)
        self.assertEqual(assistant_message_data['id'], messages[1].id)
        self.assertEqual(
            conversation_data,
            ConversationSerializer(conversation).data,
        )
        self.assertEqual(
            user_message_data,
            MessageSerializer(messages[0]).data,
        )
        self.assertEqual(
            assistant_message_data,
            MessageSerializer(messages[1]).data,
        )

        mock_factory.assert_called_once_with()
        self.assertEqual(len(provider.requests), 1)
        request = provider.requests[0]
        self.assertEqual(
            request.messages,
            (
                AIMessage(
                    role='system',
                    content=AUREN_SYSTEM_PROMPT,
                ),
                AIMessage(role='user', content='  Hello AUREN  '),
            ),
        )
        self.assertIsNone(request.temperature)
        self.assertIsNone(request.max_output_tokens)
        self.assertEqual(len(request.tools), 10)
        self.assertEqual(request.tool_choice, 'auto')

    def test_command_reuses_owned_conversation_and_includes_history(self):
        conversation = self.create_conversation(title='Existing')
        old_updated_at = timezone.now() - timedelta(days=2)
        Conversation.objects.filter(pk=conversation.pk).update(
            updated_at=old_updated_at,
        )
        self.create_message(
            conversation,
            content='Earlier user message',
            role=Message.Role.USER,
        )
        self.create_message(
            conversation,
            content='Earlier assistant reply',
            role=Message.Role.ASSISTANT,
        )
        self.create_message(
            conversation,
            content='Stored system context',
            role=Message.Role.SYSTEM,
        )
        other_conversation = self.create_conversation(title='Other')
        self.create_message(
            other_conversation,
            content='Other conversation message',
            role=Message.Role.USER,
        )
        provider = FakeProvider(content='New assistant reply')
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {
                    'conversation_id': conversation.id,
                    'message': 'New user message',
                },
                format='json',
            )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        data = response.data['data']
        self.assertEqual(data['conversation']['id'], conversation.id)
        conversation.refresh_from_db()
        self.assertGreater(conversation.updated_at, old_updated_at)
        self.assertEqual(
            data['conversation'],
            ConversationSerializer(conversation).data,
        )
        self.assertEqual(
            [
                message.role
                for message in conversation.messages.order_by(
                    'created_at',
                    'id',
                )
            ],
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
                AIMessage(role='user', content='New user message'),
            ),
        )

    def test_command_returns_404_for_missing_or_foreign_conversation(self):
        foreign_conversation = self.create_conversation(
            owner=self.other_user,
            title='Foreign',
        )
        self.create_message(
            foreign_conversation,
            content='Foreign message',
            role=Message.Role.USER,
        )
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()
        self.authenticate()

        with patch(
            PROVIDER_FACTORY_PATCH,
            return_value=provider,
        ) as mock_factory:
            for conversation_id in (foreign_conversation.id, 999999):
                with self.subTest(conversation_id=conversation_id):
                    response = self.client.post(
                        COMMAND_URL,
                        {
                            'conversation_id': conversation_id,
                            'message': 'Hello AUREN',
                        },
                        format='json',
                    )
                    self.assert_error_envelope(
                        response,
                        status.HTTP_404_NOT_FOUND,
                        code='NOT_FOUND',
                    )
                    self.assertEqual(
                        response.data['error']['message'],
                        'The requested resource was not found.',
                    )

        mock_factory.assert_not_called()
        self.assertEqual(provider.requests, [])
        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)

    def test_command_maps_ai_engine_errors_and_keeps_user_message(self):
        error_cases = [
            (
                AIProviderNotConfiguredError(),
                status.HTTP_503_SERVICE_UNAVAILABLE,
                'AI_PROVIDER_NOT_CONFIGURED',
            ),
            (
                InvalidAIRequestError(),
                status.HTTP_400_BAD_REQUEST,
                'INVALID_AI_REQUEST',
            ),
            (
                AIProviderError(),
                status.HTTP_502_BAD_GATEWAY,
                'AI_PROVIDER_ERROR',
            ),
            (
                AIProviderNetworkError(),
                status.HTTP_503_SERVICE_UNAVAILABLE,
                'NETWORK_UNAVAILABLE',
            ),
            (
                AIProviderTimeoutError(),
                status.HTTP_504_GATEWAY_TIMEOUT,
                'OPERATION_TIMEOUT',
            ),
            (
                AIEngineError(),
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                'AI_ENGINE_ERROR',
            ),
        ]
        self.authenticate()

        for index, (error, expected_status, expected_code) in enumerate(
            error_cases
        ):
            with self.subTest(code=expected_code):
                provider = FakeProvider(error=error)
                message = f'Failing command {index}'
                conversation_count = Conversation.objects.count()
                message_count = Message.objects.count()

                with patch(
                    PROVIDER_FACTORY_PATCH,
                    return_value=provider,
                ):
                    response = self.client.post(
                        COMMAND_URL,
                        {'message': message},
                        format='json',
                    )

                self.assert_error_envelope(
                    response,
                    expected_status,
                    code=expected_code,
                )
                self.assertEqual(
                    response.data['error']['message'],
                    error.message,
                )
                self.assertNotIn(message, str(response.data))
                self.assertNotIn(
                    'nvidia/nemotron-3.5-lightning:free',
                    str(response.data),
                )
                for forbidden in FORBIDDEN_ERROR_STRINGS:
                    self.assertNotIn(forbidden, str(response.data))
                self.assertEqual(len(provider.requests), 1)
                self.assertEqual(
                    Conversation.objects.count(),
                    conversation_count + 1,
                )
                self.assertEqual(
                    Message.objects.count(),
                    message_count + 1,
                )
                user_message = Message.objects.get(
                    role=Message.Role.USER,
                    content=message,
                )
                self.assertEqual(
                    user_message.conversation.owner,
                    self.user,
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

    def test_command_maps_provider_factory_failure_and_keeps_user_message(self):
        message = 'Factory failure command'
        observed = {}

        def failing_factory():
            observed['user_message_exists'] = Message.objects.filter(
                role=Message.Role.USER,
                content=message,
            ).exists()
            raise AIProviderNotConfiguredError(
                'AI_PROVIDER must be set to "openrouter".'
            )

        self.authenticate()

        with patch(
            PROVIDER_FACTORY_PATCH,
            side_effect=failing_factory,
        ) as mock_factory:
            response = self.client.post(
                COMMAND_URL,
                {'message': message},
                format='json',
            )

        mock_factory.assert_called_once_with()
        self.assertTrue(observed['user_message_exists'])
        self.assert_error_envelope(
            response,
            status.HTTP_503_SERVICE_UNAVAILABLE,
            code='AI_PROVIDER_NOT_CONFIGURED',
        )
        self.assertEqual(
            response.data['error']['message'],
            'AI_PROVIDER must be set to "openrouter".',
        )
        self.assertNotIn(message, str(response.data))
        for forbidden in FORBIDDEN_ERROR_STRINGS:
            self.assertNotIn(forbidden, str(response.data))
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

    def test_command_maps_malformed_provider_response_without_assistant_message(self):
        message = 'Malformed response command'
        provider = FakeProvider(response=object())
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': message},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_502_BAD_GATEWAY,
            code='AI_PROVIDER_ERROR',
        )
        self.assertEqual(
            response.data['error']['message'],
            'The AI provider returned an invalid response.',
        )
        self.assertNotIn(message, str(response.data))
        for forbidden in FORBIDDEN_ERROR_STRINGS:
            self.assertNotIn(forbidden, str(response.data))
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

    def test_command_maps_invalid_context_setting_to_safe_engine_error(self):
        provider = FakeProvider()
        message = 'Invalid context configuration'
        self.authenticate()

        with override_settings(AI_CONTEXT_MAX_MESSAGES=0):
            with patch(
                PROVIDER_FACTORY_PATCH,
                return_value=provider,
            ) as mock_factory:
                response = self.client.post(
                    COMMAND_URL,
                    {'message': message},
                    format='json',
                )

        mock_factory.assert_not_called()
        self.assertEqual(provider.requests, [])
        self.assert_error_envelope(
            response,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code='AI_ENGINE_ERROR',
        )
        self.assertEqual(
            response.data['error']['message'],
            'AI_CONTEXT_MAX_MESSAGES must be a positive integer.',
        )
        self.assertNotIn(message, str(response.data))
        for forbidden in FORBIDDEN_ERROR_STRINGS:
            self.assertNotIn(forbidden, str(response.data))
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

    def test_existing_conversation_message_endpoint_is_unchanged(self):
        conversation = self.create_conversation(title='Manual messages')
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH) as mock_factory:
            response = self.client.post(
                f'/api/v1/conversations/{conversation.id}/messages/',
                {'content': 'Manual user message'},
                format='json',
            )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        mock_factory.assert_not_called()
        messages = list(conversation.messages.all())
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].role, Message.Role.USER)
        self.assertEqual(messages[0].content, 'Manual user message')


class AssistantToolCallingAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='assistant-tool-owner',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-assistant-tool-owner',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def create_device(self, owner=None, identifier='device-1', capabilities=()):
        device = Device.objects.create(
            owner=owner or self.user,
            device_identifier=identifier,
            name='Test device',
        )
        for action, supported in capabilities:
            DeviceCapability.objects.create(
                device=device,
                action=action,
                supported=supported,
                execution_mode='normal',
                details={},
            )
        return device

    def tool_response(self, content='', tool_calls=()):
        return AIResponse(
            content=content,
            model='nvidia/nemotron-3.5-lightning:free',
            finish_reason='completed',
            usage=AIUsage(input_tokens=10, output_tokens=5, total_tokens=15),
            tool_calls=list(tool_calls),
        )

    def assert_error_envelope(self, response, status_code, code=None):
        self.assertEqual(response.status_code, status_code)
        self.assertFalse(response.data['success'])
        self.assertEqual(set(response.data.keys()), {'success', 'error'})
        self.assertEqual(
            set(response.data['error'].keys()),
            {'code', 'message'},
        )
        if code is not None:
            self.assertEqual(response.data['error']['code'], code)

    def test_command_rejects_invalid_device_id_without_persistence(self):
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()
        self.authenticate()

        invalid_payloads = [
            {'message': 'Hello', 'device_id': 0},
            {'message': 'Hello', 'device_id': -1},
            {'message': 'Hello', 'device_id': '1'},
            {'message': 'Hello', 'device_id': 1.0},
            {'message': 'Hello', 'device_id': True},
            {'message': 'Hello', 'device_id': False},
            {'message': 'Hello', 'device_id': None},
            {'message': 'Hello', 'device_id': 'abc'},
        ]
        with patch(
            PROVIDER_FACTORY_PATCH,
            return_value=provider,
        ) as mock_factory:
            for payload in invalid_payloads:
                with self.subTest(payload=payload):
                    response = self.client.post(
                        COMMAND_URL,
                        payload,
                        format='json',
                    )
                    self.assert_error_envelope(
                        response,
                        status.HTTP_400_BAD_REQUEST,
                        code='VALIDATION_ERROR',
                    )

        mock_factory.assert_not_called()
        self.assertEqual(provider.requests, [])
        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)

    def test_command_returns_404_for_missing_or_foreign_device(self):
        foreign_device = self.create_device(
            owner=self.other_user,
            identifier='foreign-device',
        )
        provider = FakeProvider()
        conversation_count = Conversation.objects.count()
        message_count = Message.objects.count()
        self.authenticate()

        with patch(
            PROVIDER_FACTORY_PATCH,
            return_value=provider,
        ) as mock_factory:
            for device_id in (foreign_device.id, 999999):
                with self.subTest(device_id=device_id):
                    response = self.client.post(
                        COMMAND_URL,
                        {
                            'message': 'Hello AUREN',
                            'device_id': device_id,
                        },
                        format='json',
                    )
                    self.assert_error_envelope(
                        response,
                        status.HTTP_404_NOT_FOUND,
                        code='NOT_FOUND',
                    )

        mock_factory.assert_not_called()
        self.assertEqual(provider.requests, [])
        self.assertEqual(Conversation.objects.count(), conversation_count)
        self.assertEqual(Message.objects.count(), message_count)

    def test_command_returns_tool_call_only_response(self):
        device = self.create_device(
            capabilities=[('wifi.set', True)],
        )
        provider = FakeProvider(
            response=self.tool_response(
                content='',
                tool_calls=[
                    AIToolCall(
                        call_id='call_abc123',
                        name='wifi.set',
                        arguments={'enabled': True},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {
                    'message': 'Turn on Wi-Fi',
                    'device_id': device.id,
                },
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['success'])
        self.assertEqual(
            response.data['message'],
            'Assistant response generated successfully.',
        )
        data = response.data['data']
        self.assertEqual(
            set(data.keys()),
            {
                'conversation',
                'user_message',
                'assistant_message',
                'tool_requests',
            },
        )
        self.assertIsNone(data['assistant_message'])
        self.assertEqual(
            data['tool_requests'],
            [
                {
                    'tool_call_id': 'call_abc123',
                    'type': 'wifi.set',
                    'arguments': {'enabled': True},
                    'device_id': device.id,
                    'requires_confirmation': True,
                }
            ],
        )
        for request in data['tool_requests']:
            self.assertEqual(
                set(request.keys()),
                {
                    'tool_call_id',
                    'type',
                    'arguments',
                    'device_id',
                    'requires_confirmation',
                },
            )
        for forbidden in (
            'required_capabilities',
            'permission_requirements',
            'expected_result',
            'capabilities',
            'nvidia/nemotron-3.5-lightning:free',
            'finish_reason',
            'input_tokens',
        ):
            self.assertNotIn(forbidden, str(response.data))

        conversation = Conversation.objects.get(pk=data['conversation']['id'])
        self.assertEqual(
            list(conversation.messages.values_list('role', flat=True)),
            ['user'],
        )

    def test_command_returns_text_and_tool_calls(self):
        device = self.create_device(
            capabilities=[('wifi.set', True)],
        )
        provider = FakeProvider(
            response=self.tool_response(
                content='Requesting Wi-Fi change.',
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='wifi.set',
                        arguments={'enabled': True},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {
                    'message': 'Turn on Wi-Fi',
                    'device_id': device.id,
                },
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data.keys()),
            {'success', 'data', 'message'},
        )
        data = response.data['data']
        self.assertEqual(
            set(data.keys()),
            {
                'conversation',
                'user_message',
                'assistant_message',
                'tool_requests',
            },
        )
        self.assertEqual(
            data['assistant_message']['content'],
            'Requesting Wi-Fi change.',
        )
        self.assertEqual(len(data['tool_requests']), 1)
        self.assertEqual(
            set(data['tool_requests'][0].keys()),
            {
                'tool_call_id',
                'type',
                'arguments',
                'device_id',
                'requires_confirmation',
            },
        )
        for forbidden in FORBIDDEN_METADATA_STRINGS:
            self.assertNotIn(forbidden, str(response.data))
        conversation = Conversation.objects.get(pk=data['conversation']['id'])
        self.assertEqual(
            list(conversation.messages.values_list('role', flat=True)),
            ['user', 'assistant'],
        )

    def test_command_preserves_multiple_tool_call_order(self):
        device = self.create_device(
            capabilities=[
                ('wifi.set', True),
                ('mobile_data.set', True),
                ('bluetooth.set', True),
            ],
        )
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_wifi',
                        name='wifi.set',
                        arguments={'enabled': True},
                    ),
                    AIToolCall(
                        call_id='call_mobile',
                        name='mobile_data.set',
                        arguments={'enabled': True},
                    ),
                    AIToolCall(
                        call_id='call_bluetooth',
                        name='bluetooth.set',
                        arguments={'enabled': True},
                    ),
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {
                    'message': 'Turn on connectivity',
                    'device_id': device.id,
                },
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data['data'].keys()),
            {
                'conversation',
                'user_message',
                'assistant_message',
                'tool_requests',
            },
        )
        tool_requests = response.data['data']['tool_requests']
        self.assertEqual(
            [request['tool_call_id'] for request in tool_requests],
            ['call_wifi', 'call_mobile', 'call_bluetooth'],
        )
        self.assertEqual(
            [request['requires_confirmation'] for request in tool_requests],
            [True, True, True],
        )
        for request in tool_requests:
            self.assertEqual(
                set(request.keys()),
                {
                    'tool_call_id',
                    'type',
                    'arguments',
                    'device_id',
                    'requires_confirmation',
                },
            )
        for forbidden in FORBIDDEN_METADATA_STRINGS:
            self.assertNotIn(forbidden, str(response.data))

    def test_command_missing_device_for_capability_tool_returns_404(self):
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='wifi.set',
                        arguments={'enabled': True},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Turn on Wi-Fi'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_404_NOT_FOUND,
            code='NOT_FOUND',
        )
        user_message = Message.objects.get(
            role=Message.Role.USER,
            content='Turn on Wi-Fi',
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

    def test_command_unsupported_capability_returns_422(self):
        device = self.create_device(
            capabilities=[('wifi.set', False)],
        )
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='wifi.set',
                        arguments={'enabled': True},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {
                    'message': 'Turn on Wi-Fi',
                    'device_id': device.id,
                },
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            code='CAPABILITY_UNAVAILABLE',
        )
        user_message = Message.objects.get(
            role=Message.Role.USER,
            content='Turn on Wi-Fi',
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

    def test_command_unknown_tool_returns_400(self):
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='unknown.tool',
                        arguments={},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Do something'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_400_BAD_REQUEST,
            code='TOOL_NOT_FOUND',
        )
        self.assertEqual(
            Message.objects.filter(role=Message.Role.ASSISTANT).count(),
            0,
        )

    def test_command_invalid_tool_arguments_returns_400(self):
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='assistant.stop',
                        arguments={'mode': 'invalid'},
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Stop'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_400_BAD_REQUEST,
            code='INVALID_ARGUMENTS',
        )
        self.assertEqual(
            set(response.data['error'].keys()),
            {'code', 'message'},
        )
        self.assertNotIn('mode', str(response.data))
        self.assertNotIn('errors', response.data['error'])
        self.assertNotIn('errors', str(response.data))
        self.assertNotIn(
            'Must be one of the allowed values.',
            str(response.data),
        )
        self.assertEqual(
            Message.objects.filter(role=Message.Role.ASSISTANT).count(),
            0,
        )

    def test_command_unexpected_tool_argument_detail_is_not_exposed(self):
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='assistant.stop',
                        arguments={
                            'mode': 'stop',
                            'unexpected': 'secret-value',
                        },
                    )
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Stop'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_400_BAD_REQUEST,
            code='INVALID_ARGUMENTS',
        )
        self.assertEqual(
            set(response.data['error'].keys()),
            {'code', 'message'},
        )
        self.assertNotIn('unexpected', str(response.data))
        self.assertNotIn('secret-value', str(response.data))
        self.assertNotIn('errors', response.data['error'])
        self.assertNotIn(
            'This argument is not allowed.',
            str(response.data),
        )
        self.assertEqual(
            Message.objects.filter(role=Message.Role.ASSISTANT).count(),
            0,
        )

    def test_command_maps_tool_registry_errors(self):
        device = self.create_device(
            capabilities=[('wifi.set', True)],
        )
        error_cases = [
            (
                ToolAuthorizationError(),
                status.HTTP_403_FORBIDDEN,
                'PERMISSION_DENIED',
            ),
            (
                AuthenticationRequiredError(),
                status.HTTP_401_UNAUTHORIZED,
                'AUTHENTICATION_REQUIRED',
            ),
            (
                ToolRegistryError(),
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                'TOOL_ERROR',
            ),
        ]
        self.authenticate()

        for error, expected_status, expected_code in error_cases:
            with self.subTest(code=expected_code):
                provider = FakeProvider(
                    response=self.tool_response(
                        tool_calls=[
                            AIToolCall(
                                call_id='call_1',
                                name='wifi.set',
                                arguments={'enabled': True},
                            )
                        ],
                    )
                )
                with patch(
                    PROVIDER_FACTORY_PATCH,
                    return_value=provider,
                ):
                    with patch(
                        'apps.ai_engine.orchestrator.validate_tool_request',
                        side_effect=error,
                    ):
                        response = self.client.post(
                            COMMAND_URL,
                            {
                                'message': 'Turn on Wi-Fi',
                                'device_id': device.id,
                            },
                            format='json',
                        )

                self.assert_error_envelope(
                    response,
                    expected_status,
                    code=expected_code,
                )
                self.assertEqual(
                    response.data['error']['message'],
                    error.message,
                )
                self.assertNotIn('Turn on Wi-Fi', str(response.data))
                self.assertNotIn(
                    'nvidia/nemotron-3.5-lightning:free',
                    str(response.data),
                )
                for forbidden in FORBIDDEN_ERROR_STRINGS:
                    self.assertNotIn(forbidden, str(response.data))
                self.assertEqual(
                    Message.objects.filter(
                        role=Message.Role.ASSISTANT,
                    ).count(),
                    0,
                )

    def test_command_duplicate_tool_call_ids_returns_502(self):
        provider = FakeProvider(
            response=self.tool_response(
                tool_calls=[
                    AIToolCall(
                        call_id='call_1',
                        name='assistant.stop',
                        arguments={},
                    ),
                    AIToolCall(
                        call_id='call_1',
                        name='assistant.stop',
                        arguments={},
                    ),
                ],
            )
        )
        self.authenticate()

        with patch(PROVIDER_FACTORY_PATCH, return_value=provider):
            response = self.client.post(
                COMMAND_URL,
                {'message': 'Stop'},
                format='json',
            )

        self.assert_error_envelope(
            response,
            status.HTTP_502_BAD_GATEWAY,
            code='AI_PROVIDER_ERROR',
        )
        self.assertEqual(
            Message.objects.filter(role=Message.Role.ASSISTANT).count(),
            0,
        )
