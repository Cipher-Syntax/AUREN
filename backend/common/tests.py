"""Cross-app API envelope, security, throttling, and sensitive-data tests."""

import json
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, override_settings
from rest_framework import status
from rest_framework.exceptions import (
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
    ValidationError,
)
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from common.api import error_payload, exception_handler, success_payload
from common.views import bad_request, not_found, server_error

User = get_user_model()

HEALTH_URL = '/health/'
LOGIN_URL = '/api/v1/auth/login/'
REGISTER_URL = '/api/v1/auth/register/'
REFRESH_URL = '/api/v1/auth/refresh/'
LOGOUT_URL = '/api/v1/auth/logout/'
DEVICES_URL = '/api/v1/devices/'
CONVERSATIONS_URL = '/api/v1/conversations/'
ASSISTANT_COMMAND_URL = '/api/v1/assistant/command/'
PROVIDER_FACTORY_PATCH = 'apps.ai_engine.orchestrator.get_configured_provider'

DEVICE_FIELDS = {
    'id',
    'device_identifier',
    'name',
    'manufacturer',
    'model',
    'android_version',
    'app_version',
    'status',
    'last_seen_at',
    'created_at',
    'updated_at',
}
CAPABILITY_FIELDS = {'action', 'supported', 'execution_mode', 'details'}
CONVERSATION_FIELDS = {'id', 'title', 'created_at', 'updated_at'}
MESSAGE_FIELDS = {'id', 'role', 'content', 'created_at', 'updated_at'}
FORBIDDEN_RESOURCE_KEYS = {
    'owner',
    'user',
    'password',
    'token',
    'access',
    'refresh',
    'api_key',
}


def collect_keys(value):
    """Return every dictionary key nested inside a JSON-compatible value."""
    keys = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(key)
            keys.update(collect_keys(child))
    elif isinstance(value, list):
        for item in value:
            keys.update(collect_keys(item))
    return keys


class ApiHelperTests(SimpleTestCase):
    def test_success_payload_has_exact_envelope_keys(self):
        payload = success_payload(data={'status': 'ok'}, message='Done.')

        self.assertEqual(
            payload,
            {
                'success': True,
                'data': {'status': 'ok'},
                'message': 'Done.',
            },
        )
        self.assertEqual(set(payload.keys()), {'success', 'data', 'message'})

    def test_error_payload_has_exact_envelope_keys(self):
        payload = error_payload(
            code='VALIDATION_ERROR',
            message='The supplied request is invalid.',
        )

        self.assertEqual(
            payload,
            {
                'success': False,
                'error': {
                    'code': 'VALIDATION_ERROR',
                    'message': 'The supplied request is invalid.',
                },
            },
        )
        self.assertEqual(set(payload.keys()), {'success', 'error'})
        self.assertEqual(set(payload['error'].keys()), {'code', 'message'})


class ExceptionHandlerMappingTests(SimpleTestCase):
    def assert_mapped(self, exception, status_code, code, message):
        response = exception_handler(exception, {})

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, status_code)
        self.assertEqual(response.data, error_payload(code, message))
        self.assertEqual(set(response.data.keys()), {'success', 'error'})
        self.assertEqual(set(response.data['error'].keys()), {'code', 'message'})

    def test_drf_exceptions_map_to_standard_error_envelopes(self):
        cases = [
            (
                ValidationError('invalid input'),
                status.HTTP_400_BAD_REQUEST,
                'VALIDATION_ERROR',
                'The supplied request is invalid.',
            ),
            (
                NotAuthenticated(),
                status.HTTP_401_UNAUTHORIZED,
                'AUTHENTICATION_REQUIRED',
                'Authentication is required.',
            ),
            (
                PermissionDenied(),
                status.HTTP_403_FORBIDDEN,
                'PERMISSION_DENIED',
                'You do not have permission to perform this action.',
            ),
            (
                NotFound(),
                status.HTTP_404_NOT_FOUND,
                'NOT_FOUND',
                'The requested resource was not found.',
            ),
            (
                MethodNotAllowed('GET'),
                status.HTTP_405_METHOD_NOT_ALLOWED,
                'METHOD_NOT_ALLOWED',
                'This request method is not allowed.',
            ),
            (
                UnsupportedMediaType('text/plain'),
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                'UNSUPPORTED_MEDIA_TYPE',
                'The supplied media type is not supported.',
            ),
            (
                Throttled(wait=1),
                status.HTTP_429_TOO_MANY_REQUESTS,
                'RATE_LIMIT_EXCEEDED',
                'Request rate limit exceeded.',
            ),
        ]

        for exception, status_code, code, message in cases:
            with self.subTest(exception=type(exception).__name__):
                self.assert_mapped(exception, status_code, code, message)


class HandlerViewTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def assert_json_error(self, response, status_code, code, message):
        self.assertEqual(response.status_code, status_code)
        self.assertEqual(
            response['Content-Type'].split(';')[0],
            'application/json',
        )
        payload = json.loads(response.content)
        self.assertEqual(payload, error_payload(code, message))
        self.assertEqual(set(payload.keys()), {'success', 'error'})
        self.assertEqual(set(payload['error'].keys()), {'code', 'message'})

    def test_bad_request_handler_returns_standard_envelope(self):
        response = bad_request(self.factory.get('/'), Exception('bad request'))

        self.assert_json_error(
            response,
            status.HTTP_400_BAD_REQUEST,
            'VALIDATION_ERROR',
            'The supplied request is invalid.',
        )

    def test_not_found_handler_returns_standard_envelope(self):
        response = not_found(self.factory.get('/missing/'))

        self.assert_json_error(
            response,
            status.HTTP_404_NOT_FOUND,
            'NOT_FOUND',
            'The requested resource was not found.',
        )

    def test_server_error_handler_returns_standard_envelope(self):
        response = server_error(self.factory.get('/'))

        self.assert_json_error(
            response,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            'API_ERROR',
            'The request could not be completed.',
        )


class ApiEnvelopeEndpointTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def assert_json_error(self, response, status_code, code, message):
        self.assertEqual(response.status_code, status_code)
        self.assertEqual(
            response['Content-Type'].split(';')[0],
            'application/json',
        )
        payload = response.json()
        self.assertEqual(payload, error_payload(code, message))
        self.assertEqual(set(payload.keys()), {'success', 'error'})
        self.assertEqual(set(payload['error'].keys()), {'code', 'message'})

    def test_health_check_returns_standard_success_envelope(self):
        response = self.client.get(HEALTH_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response['Content-Type'].split(';')[0],
            'application/json',
        )
        payload = response.json()
        self.assertEqual(
            payload,
            {
                'success': True,
                'data': {
                    'status': 'ok',
                    'service': 'auren-backend',
                },
                'message': 'AUREN backend is healthy.',
            },
        )
        self.assertEqual(set(payload.keys()), {'success', 'data', 'message'})

    def test_malformed_json_returns_safe_validation_error(self):
        response = self.client.post(
            LOGIN_URL,
            data='{"username": "auren-user",',
            content_type='application/json',
        )

        self.assert_json_error(
            response,
            status.HTTP_400_BAD_REQUEST,
            'VALIDATION_ERROR',
            'The supplied request is invalid.',
        )
        content = response.content.decode()
        self.assertNotIn('JSON parse error', content)
        self.assertNotIn('Expecting', content)
        self.assertNotIn('Traceback', content)
        self.assertNotIn('line 1', content)

    def test_unsupported_media_type_returns_safe_error(self):
        response = self.client.post(
            LOGIN_URL,
            data='username=auren-user&password=secret',
            content_type='text/plain',
        )

        self.assert_json_error(
            response,
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            'UNSUPPORTED_MEDIA_TYPE',
            'The supplied media type is not supported.',
        )
        content = response.content.decode()
        self.assertNotIn('text/plain', content)
        self.assertNotIn('secret', content)

    @override_settings(DEBUG=True)
    def test_unknown_api_routes_return_standard_not_found_with_debug(self):
        for url in ('/api/v1/does-not-exist/', '/api/unknown/'):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assert_json_error(
                    response,
                    status.HTTP_404_NOT_FOUND,
                    'NOT_FOUND',
                    'The requested resource was not found.',
                )

    def test_method_not_allowed_returns_standard_error(self):
        response = self.client.get(LOGIN_URL)

        self.assert_json_error(
            response,
            status.HTTP_405_METHOD_NOT_ALLOWED,
            'METHOD_NOT_ALLOWED',
            'This request method is not allowed.',
        )

    def test_representative_errors_use_consistent_safe_envelopes(self):
        responses = [
            self.client.post(
                LOGIN_URL,
                data='{invalid',
                content_type='application/json',
            ),
            self.client.post(
                LOGIN_URL,
                data='username=auren-user',
                content_type='text/plain',
            ),
            self.client.get(LOGIN_URL),
            self.client.get('/api/v1/does-not-exist/'),
            self.client.get(DEVICES_URL),
            self.client.post(
                LOGIN_URL,
                {
                    'username': 'missing-user',
                    'password': 'Wrong-Passw0rd!',
                },
                format='json',
            ),
        ]
        forbidden_keys = {
            'detail',
            'errors',
            'traceback',
            'exception',
            'password',
            'token',
            'api_key',
        }

        for response in responses:
            with self.subTest(status=response.status_code):
                self.assertGreaterEqual(response.status_code, 400)
                self.assertEqual(
                    response['Content-Type'].split(';')[0],
                    'application/json',
                )
                payload = response.json()
                self.assertFalse(payload['success'])
                self.assertEqual(set(payload.keys()), {'success', 'error'})
                self.assertEqual(
                    set(payload['error'].keys()),
                    {'code', 'message'},
                )
                self.assertTrue(
                    forbidden_keys.isdisjoint(collect_keys(payload)),
                )
                content = response.content.decode()
                self.assertNotIn('Wrong-Passw0rd!', content)
                self.assertNotIn('Traceback', content)
                self.assertNotIn('sensitive internal detail', content)

    @override_settings(DEBUG=False)
    def test_unhandled_server_error_returns_safe_json_envelope(self):
        self.client.raise_request_exception = False

        with patch(
            'common.views.HealthCheckView.get',
            side_effect=RuntimeError('sensitive internal detail'),
        ):
            with self.assertLogs('django.request', level='ERROR'):
                response = self.client.get(HEALTH_URL)

        self.assert_json_error(
            response,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            'API_ERROR',
            'The request could not be completed.',
        )
        content = response.content.decode()
        self.assertNotIn('sensitive internal detail', content)
        self.assertNotIn('RuntimeError', content)
        self.assertNotIn('Traceback', content)
        self.assertNotIn('exception', content)


class AuthenticationBoundaryTests(APITestCase):
    password = 'V3ry-Str0ng-Passw0rd!'

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='boundary-user',
            password=cls.password,
        )

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def assert_authentication_required(self, response, token=None):
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            response['Content-Type'].split(';')[0],
            'application/json',
        )
        payload = response.json()
        self.assertEqual(
            payload,
            error_payload(
                'AUTHENTICATION_REQUIRED',
                'Authentication is required.',
            ),
        )
        if token is not None:
            self.assertNotIn(token, response.content.decode())

    def test_protected_endpoints_reject_missing_credentials(self):
        with patch(PROVIDER_FACTORY_PATCH) as mock_factory:
            responses = [
                self.client.get(DEVICES_URL),
                self.client.get(CONVERSATIONS_URL),
                self.client.post(
                    ASSISTANT_COMMAND_URL,
                    {'message': 'Hello AUREN'},
                    format='json',
                ),
            ]

        mock_factory.assert_not_called()
        for response in responses:
            with self.subTest(status=response.status_code):
                self.assert_authentication_required(response)

    def test_valid_access_token_is_accepted_on_protected_endpoints(self):
        access = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        for url in (DEVICES_URL, CONVERSATIONS_URL):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    response['Content-Type'].split(';')[0],
                    'application/json',
                )
                payload = response.json()
                self.assertTrue(payload['success'])
                self.assertEqual(
                    set(payload.keys()),
                    {'success', 'data', 'message'},
                )
                self.assertNotIn(access, response.content.decode())

    def test_invalid_token_forms_are_rejected_without_echoing_token(self):
        valid_refresh = str(RefreshToken.for_user(self.user))
        expired = AccessToken.for_user(self.user)
        expired.set_exp(lifetime=-timedelta(seconds=1))
        expired_token = str(expired)
        inactive_user = User.objects.create_user(
            username='inactive-boundary-user',
            password=self.password,
        )
        inactive_token = str(AccessToken.for_user(inactive_user))
        inactive_user.is_active = False
        inactive_user.save(update_fields=['is_active'])
        cases = [
            (
                'malformed',
                'Bearer not-a-valid-access-token',
                'not-a-valid-access-token',
            ),
            ('malformed-empty', 'Bearer ', 'Bearer'),
            ('malformed-scheme', 'Token not-a-valid-access-token', 'not-a-valid-access-token'),
            ('expired', f'Bearer {expired_token}', expired_token),
            ('refresh-as-access', f'Bearer {valid_refresh}', valid_refresh),
            ('inactive-user', f'Bearer {inactive_token}', inactive_token),
        ]

        for label, header, token in cases:
            self.client.credentials(HTTP_AUTHORIZATION=header)
            for url in (DEVICES_URL, CONVERSATIONS_URL):
                with self.subTest(case=label, url=url):
                    response = self.client.get(url)
                    self.assert_authentication_required(
                        response,
                        token=token,
                    )

    def test_public_health_endpoint_ignores_invalid_authorization_header(self):
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer not-a-valid-access-token',
        )

        response = self.client.get(HEALTH_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payload = response.json()
        self.assertTrue(payload['success'])
        self.assertEqual(
            payload['data'],
            {'status': 'ok', 'service': 'auren-backend'},
        )


class GlobalRateLimitingTests(APITestCase):
    password = 'V3ry-Str0ng-Passw0rd!'

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='throttle-user',
            password=cls.password,
        )

    def setUp(self):
        cache.clear()
        self.throttle_rates_patch = patch.object(
            SimpleRateThrottle,
            'THROTTLE_RATES',
            {'anon': '2/min', 'user': '2/min'},
        )
        self.throttle_rates_patch.start()
        self.addCleanup(self.throttle_rates_patch.stop)
        self.addCleanup(cache.clear)

    def tearDown(self):
        cache.clear()

    def assert_rate_limit_error(self, response):
        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
        self.assertEqual(
            response['Content-Type'].split(';')[0],
            'application/json',
        )
        payload = response.json()
        self.assertEqual(
            payload,
            error_payload(
                'RATE_LIMIT_EXCEEDED',
                'Request rate limit exceeded.',
            ),
        )
        self.assertEqual(set(payload.keys()), {'success', 'error'})
        self.assertEqual(set(payload['error'].keys()), {'code', 'message'})

    def test_throttle_configuration_is_unchanged(self):
        throttle_classes = settings.REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES']

        self.assertIn(
            'rest_framework.throttling.AnonRateThrottle',
            throttle_classes,
        )
        self.assertIn(
            'rest_framework.throttling.UserRateThrottle',
            throttle_classes,
        )
        self.assertEqual(
            settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'],
            {'anon': '100/min', 'user': '1000/min'},
        )

    def test_anonymous_requests_are_throttled_with_standard_envelope(self):
        for _ in range(2):
            response = self.client.get(HEALTH_URL)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.get(HEALTH_URL)

        self.assert_rate_limit_error(response)

    def test_authenticated_requests_are_throttled_with_standard_envelope(self):
        access = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        for _ in range(2):
            response = self.client.get(DEVICES_URL)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.get(DEVICES_URL)

        self.assert_rate_limit_error(response)


class SensitiveDataHandlingTests(APITestCase):
    password = 'V3ry-Str0ng-Passw0rd!'

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def assert_forbidden_resource_keys_absent(self, payload):
        self.assertTrue(
            FORBIDDEN_RESOURCE_KEYS.isdisjoint(collect_keys(payload)),
        )

    def test_auth_responses_minimize_user_and_token_data(self):
        register_response = self.client.post(
            REGISTER_URL,
            {
                'username': 'sensitive-user',
                'email': 'sensitive@example.com',
                'password': self.password,
            },
            format='json',
        )

        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        register_payload = register_response.json()
        self.assertEqual(
            set(register_payload.keys()),
            {'success', 'data', 'message'},
        )
        self.assertEqual(
            set(register_payload['data'].keys()),
            {'user', 'tokens'},
        )
        self.assertEqual(
            set(register_payload['data']['user'].keys()),
            {'id', 'username', 'email'},
        )
        self.assertEqual(
            set(register_payload['data']['tokens'].keys()),
            {'access', 'refresh'},
        )
        user = User.objects.get(username='sensitive-user')
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.check_password(self.password))
        register_content = register_response.content.decode()
        self.assertNotIn(self.password, register_content)
        self.assertNotIn(user.password, register_content)
        self.assertNotIn('password', collect_keys(register_payload))
        self.assertNotIn(
            register_payload['data']['tokens']['access'],
            str(register_payload['data']['user']),
        )
        self.assertNotIn(
            register_payload['data']['tokens']['refresh'],
            str(register_payload['data']['user']),
        )

        login_response = self.client.post(
            LOGIN_URL,
            {
                'username': 'sensitive-user',
                'password': self.password,
            },
            format='json',
        )

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        login_payload = login_response.json()
        self.assertEqual(
            set(login_payload['data'].keys()),
            {'user', 'tokens'},
        )
        self.assertEqual(
            set(login_payload['data']['user'].keys()),
            {'id', 'username', 'email'},
        )
        self.assertEqual(
            set(login_payload['data']['tokens'].keys()),
            {'access', 'refresh'},
        )
        login_content = login_response.content.decode()
        self.assertNotIn(self.password, login_content)
        self.assertNotIn(user.password, login_content)
        self.assertNotIn('password', collect_keys(login_payload))

        refresh_response = self.client.post(
            REFRESH_URL,
            {'refresh': login_payload['data']['tokens']['refresh']},
            format='json',
        )

        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        refresh_payload = refresh_response.json()
        self.assertEqual(set(refresh_payload['data'].keys()), {'tokens'})
        self.assertEqual(
            set(refresh_payload['data']['tokens'].keys()),
            {'access', 'refresh'},
        )
        refresh_content = refresh_response.content.decode()
        self.assertNotIn(self.password, refresh_content)
        self.assertNotIn(user.password, refresh_content)
        self.assertNotIn('password', collect_keys(refresh_payload))

        tokens = refresh_payload['data']['tokens']
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
        )
        logout_response = self.client.post(
            LOGOUT_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )

        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        logout_payload = logout_response.json()
        self.assertEqual(
            set(logout_payload.keys()),
            {'success', 'data', 'message'},
        )
        self.assertIsNone(logout_payload['data'])

    def test_resource_responses_expose_only_documented_fields(self):
        user = User.objects.create_user(
            username='resource-user',
            password=self.password,
        )
        access = str(AccessToken.for_user(user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        device_response = self.client.post(
            '/api/v1/devices/register/',
            {
                'device_identifier': 'sensitive-device',
                'name': 'Pixel 8',
                'capabilities': [
                    {
                        'action': 'flashlight.set',
                        'supported': True,
                        'execution_mode': 'normal',
                        'details': {},
                    },
                ],
            },
            format='json',
        )

        self.assertEqual(device_response.status_code, status.HTTP_201_CREATED)
        device_payload = device_response.json()
        self.assertEqual(
            set(device_payload['data']['device'].keys()),
            DEVICE_FIELDS,
        )
        self.assertEqual(
            set(device_payload['data']['capabilities'][0].keys()),
            CAPABILITY_FIELDS,
        )
        self.assert_forbidden_resource_keys_absent(device_payload)

        conversation_response = self.client.post(
            CONVERSATIONS_URL,
            {'title': 'Sensitive conversation'},
            format='json',
        )

        self.assertEqual(
            conversation_response.status_code,
            status.HTTP_201_CREATED,
        )
        conversation_payload = conversation_response.json()
        conversation_data = conversation_payload['data']['conversation']
        self.assertEqual(set(conversation_data.keys()), CONVERSATION_FIELDS)
        self.assert_forbidden_resource_keys_absent(conversation_payload)

        message_response = self.client.post(
            f"/api/v1/conversations/{conversation_data['id']}/messages/",
            {'content': 'Hello AUREN'},
            format='json',
        )

        self.assertEqual(message_response.status_code, status.HTTP_201_CREATED)
        message_payload = message_response.json()
        self.assertEqual(
            set(message_payload['data']['message'].keys()),
            MESSAGE_FIELDS,
        )
        self.assert_forbidden_resource_keys_absent(message_payload)

        devices_list = self.client.get(DEVICES_URL)
        self.assertEqual(devices_list.status_code, status.HTTP_200_OK)
        self.assert_forbidden_resource_keys_absent(devices_list.json())

        conversations_list = self.client.get(CONVERSATIONS_URL)
        self.assertEqual(conversations_list.status_code, status.HTTP_200_OK)
        self.assert_forbidden_resource_keys_absent(conversations_list.json())

        for response in (
            device_response,
            conversation_response,
            message_response,
            devices_list,
            conversations_list,
        ):
            self.assertNotIn(access, response.content.decode())

    def test_error_responses_do_not_echo_secrets_or_internal_details(self):
        User.objects.create_user(
            username='error-user',
            password=self.password,
        )
        wrong_password = 'Wrong-Passw0rd!'
        login_response = self.client.post(
            LOGIN_URL,
            {
                'username': 'error-user',
                'password': wrong_password,
            },
            format='json',
        )
        self.assertEqual(login_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn(wrong_password, login_response.content.decode())
        self.assertNotIn(self.password, login_response.content.decode())

        invalid_refresh = 'not-a-valid-refresh-token'
        refresh_response = self.client.post(
            REFRESH_URL,
            {'refresh': invalid_refresh},
            format='json',
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn(invalid_refresh, refresh_response.content.decode())

        malformed_response = self.client.post(
            LOGIN_URL,
            data='{"username": "error-user",',
            content_type='application/json',
        )
        self.assertEqual(
            malformed_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        malformed_content = malformed_response.content.decode()
        self.assertNotIn('JSON parse error', malformed_content)
        self.assertNotIn('Expecting', malformed_content)
        self.assertNotIn('Traceback', malformed_content)

        weak_password = '123'
        weak_response = self.client.post(
            REGISTER_URL,
            {'username': 'weak-user', 'password': weak_password},
            format='json',
        )
        self.assertEqual(weak_response.status_code, status.HTTP_400_BAD_REQUEST)
        weak_content = weak_response.content.decode()
        self.assertNotIn(weak_password, weak_content)
        self.assertNotIn('password', weak_content)
        self.assertNotIn('too short', weak_content.lower())

        for response in (
            login_response,
            refresh_response,
            malformed_response,
            weak_response,
        ):
            payload = response.json()
            self.assertFalse(payload['success'])
            self.assertEqual(set(payload.keys()), {'success', 'error'})
            self.assertEqual(
                set(payload['error'].keys()),
                {'code', 'message'},
            )
            self.assertTrue(
                {'password', 'token', 'errors', 'detail'}.isdisjoint(
                    collect_keys(payload),
                ),
            )
