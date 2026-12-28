"""Tests for AUREN's internal tool registry and validation services."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.urls import resolve

from apps.devices.models import Device, DeviceCapability
from config import api_urls

from .exceptions import (
    AuthenticationRequiredError,
    InvalidToolArgumentsError,
    ToolAuthorizationError,
    ToolCapabilityUnavailableError,
    ToolNotFoundError,
    ToolRegistryError,
)
from .models import ToolDefinition
from .services import list_tools, validate_tool_request

User = get_user_model()

APP_PACKAGE_PATTERN = r'^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$'
SETTINGS_SECTIONS = [
    'wifi',
    'bluetooth',
    'sound',
    'display',
    'battery',
    'apps',
    'location',
    'security',
    'accessibility',
    'device_info',
]

ENABLED_SCHEMA = {
    'type': 'object',
    'properties': {
        'enabled': {
            'type': 'boolean',
        },
    },
    'required': ['enabled'],
    'additionalProperties': False,
}

LEVEL_SCHEMA = {
    'type': 'object',
    'properties': {
        'level': {
            'type': 'integer',
            'minimum': 0,
            'maximum': 100,
        },
    },
    'required': ['level'],
    'additionalProperties': False,
}

EXPECTED_TOOL_DEFINITIONS = {
    'app.open': {
        'description': 'Open an installed application.',
        'input_schema': {
            'type': 'object',
            'properties': {
                'package_name': {
                    'type': 'string',
                    'minLength': 1,
                    'maxLength': 255,
                    'pattern': APP_PACKAGE_PATTERN,
                },
            },
            'required': ['package_name'],
            'additionalProperties': False,
        },
        'required_capabilities': ['app.open'],
        'permission_requirements': ['app_visibility'],
        'requires_confirmation': False,
        'expected_result': 'Reports the requested application launch result.',
    },
    'settings.open': {
        'description': 'Open a supported Android settings page.',
        'input_schema': {
            'type': 'object',
            'properties': {
                'section': {
                    'type': 'string',
                    'enum': SETTINGS_SECTIONS,
                },
            },
            'required': ['section'],
            'additionalProperties': False,
        },
        'required_capabilities': ['settings.open'],
        'permission_requirements': ['system_settings'],
        'requires_confirmation': False,
        'expected_result': 'Identifies the opened settings section.',
    },
    'wifi.set': {
        'description': 'Request a supported Wi-Fi operation.',
        'input_schema': ENABLED_SCHEMA,
        'required_capabilities': ['wifi.set'],
        'permission_requirements': ['wifi_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting Wi-Fi enabled state.',
    },
    'mobile_data.set': {
        'description': 'Request a supported mobile-data operation.',
        'input_schema': ENABLED_SCHEMA,
        'required_capabilities': ['mobile_data.set'],
        'permission_requirements': ['mobile_data_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting mobile-data enabled state.',
    },
    'bluetooth.set': {
        'description': 'Request a supported Bluetooth operation.',
        'input_schema': ENABLED_SCHEMA,
        'required_capabilities': ['bluetooth.set'],
        'permission_requirements': ['bluetooth_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting Bluetooth enabled state.',
    },
    'volume.set': {
        'description': 'Adjust device volume.',
        'input_schema': LEVEL_SCHEMA,
        'required_capabilities': ['volume.set'],
        'permission_requirements': ['audio_control'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting volume level.',
    },
    'brightness.set': {
        'description': 'Adjust screen brightness.',
        'input_schema': LEVEL_SCHEMA,
        'required_capabilities': ['brightness.set'],
        'permission_requirements': ['brightness_control'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting brightness level.',
    },
    'flashlight.set': {
        'description': 'Enable or disable the flashlight.',
        'input_schema': ENABLED_SCHEMA,
        'required_capabilities': ['flashlight.set'],
        'permission_requirements': ['camera'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting flashlight enabled state.',
    },
    'device.info': {
        'description': 'Retrieve supported device information.',
        'input_schema': {
            'type': 'object',
            'properties': {},
            'required': [],
            'additionalProperties': False,
        },
        'required_capabilities': ['device.info'],
        'permission_requirements': [],
        'requires_confirmation': False,
        'expected_result': 'Returns supported device information.',
    },
    'assistant.stop': {
        'description': 'Stop or pause assistant operation.',
        'input_schema': {
            'type': 'object',
            'properties': {
                'mode': {
                    'type': 'string',
                    'enum': ['stop', 'pause'],
                    'default': 'stop',
                },
            },
            'required': [],
            'additionalProperties': False,
        },
        'required_capabilities': [],
        'permission_requirements': [],
        'requires_confirmation': False,
        'expected_result': 'Reports whether assistant operation was stopped or paused.',
    },
}

TOOL_REPRESENTATION_FIELDS = {
    'name',
    'description',
    'input_schema',
    'required_capabilities',
    'permission_requirements',
    'requires_confirmation',
    'expected_result',
}

VALID_ARGUMENTS = {
    'app.open': {'package_name': 'com.example.app'},
    'settings.open': {'section': 'wifi'},
    'wifi.set': {'enabled': True},
    'mobile_data.set': {'enabled': True},
    'bluetooth.set': {'enabled': True},
    'volume.set': {'level': 50},
    'brightness.set': {'level': 50},
    'flashlight.set': {'enabled': True},
    'device.info': {},
    'assistant.stop': {},
}


class ToolRegistryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='tool-owner',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-tool-owner',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def create_device(self, owner=None, identifier='device-1', name='Pixel 8'):
        return Device.objects.create(
            owner=owner or self.user,
            device_identifier=identifier,
            name=name,
        )

    def create_capability(
        self,
        device,
        action,
        supported=True,
        execution_mode='normal',
        details=None,
    ):
        return DeviceCapability.objects.create(
            device=device,
            action=action,
            supported=supported,
            execution_mode=execution_mode,
            details=details or {},
        )

    def assert_registry_error(self, exception_class, code, callable_object, *args, **kwargs):
        with self.assertRaises(exception_class) as context:
            callable_object(*args, **kwargs)
        exception = context.exception
        self.assertIsInstance(exception, ToolRegistryError)
        self.assertEqual(exception.code, code)
        self.assertTrue(exception.message)
        self.assertEqual(str(exception), exception.message)
        return exception

    # Seed and registry listing

    def test_seeded_tool_definitions_match_spec(self):
        self.assertEqual(ToolDefinition.objects.count(), 10)
        self.assertEqual(
            set(ToolDefinition.objects.values_list('name', flat=True)),
            set(EXPECTED_TOOL_DEFINITIONS),
        )

        for name, expected in EXPECTED_TOOL_DEFINITIONS.items():
            with self.subTest(tool=name):
                tool = ToolDefinition.objects.get(name=name)
                self.assertEqual(tool.description, expected['description'])
                self.assertEqual(tool.input_schema, expected['input_schema'])
                self.assertEqual(
                    tool.required_capabilities,
                    expected['required_capabilities'],
                )
                self.assertEqual(
                    tool.permission_requirements,
                    expected['permission_requirements'],
                )
                self.assertEqual(
                    tool.requires_confirmation,
                    expected['requires_confirmation'],
                )
                self.assertEqual(tool.expected_result, expected['expected_result'])
                self.assertIsNotNone(tool.created_at)
                self.assertIsNotNone(tool.updated_at)
                self.assertEqual(str(tool), name)

    def test_list_tools_returns_all_definitions_ordered_by_name(self):
        tools = list_tools()

        self.assertEqual(
            [tool['name'] for tool in tools],
            sorted(EXPECTED_TOOL_DEFINITIONS),
        )
        for tool in tools:
            with self.subTest(tool=tool['name']):
                self.assertEqual(set(tool.keys()), TOOL_REPRESENTATION_FIELDS)
                self.assertEqual(
                    tool,
                    {
                        'name': tool['name'],
                        **EXPECTED_TOOL_DEFINITIONS[tool['name']],
                    },
                )

    def test_no_tools_http_routes_exist(self):
        self.assertFalse(
            any('tools' in str(pattern.pattern) for pattern in api_urls.urlpatterns)
        )

        for url in ('/api/v1/tools/', '/api/v1/tools/validate/'):
            with self.subTest(url=url):
                match = resolve(url)
                self.assertEqual(match.url_name, 'api-not-found')

                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.json(),
                    {
                        'success': False,
                        'error': {
                            'code': 'NOT_FOUND',
                            'message': 'The requested resource was not found.',
                        },
                    },
                )

    # Authentication, existence, and argument validation

    def test_validation_requires_authenticated_user(self):
        for user in (None, AnonymousUser()):
            with self.subTest(user=user):
                self.assert_registry_error(
                    AuthenticationRequiredError,
                    'AUTHENTICATION_REQUIRED',
                    validate_tool_request,
                    user,
                    'device.info',
                    {},
                )

        self.assert_registry_error(
            AuthenticationRequiredError,
            'AUTHENTICATION_REQUIRED',
            validate_tool_request,
            None,
            'unknown.tool',
            'not-an-object',
        )

    def test_unknown_and_malformed_tool_names_are_rejected(self):
        for tool_name in (
            'unknown.tool',
            'app.open.extra',
            'APP.OPEN',
            'wifi-set',
            '',
            None,
            123,
            [],
            {},
        ):
            with self.subTest(tool_name=tool_name):
                self.assert_registry_error(
                    ToolNotFoundError,
                    'TOOL_NOT_FOUND',
                    validate_tool_request,
                    self.user,
                    tool_name,
                    {},
                )

    def test_non_object_arguments_are_rejected_for_every_tool(self):
        for tool_name in EXPECTED_TOOL_DEFINITIONS:
            for arguments in (None, [], ['enabled'], 'text', 5, True):
                with self.subTest(tool=tool_name, arguments=arguments):
                    self.assert_registry_error(
                        InvalidToolArgumentsError,
                        'INVALID_ARGUMENTS',
                        validate_tool_request,
                        self.user,
                        tool_name,
                        arguments,
                    )

    def test_missing_required_arguments_are_rejected(self):
        for tool_name, expected in EXPECTED_TOOL_DEFINITIONS.items():
            required = expected['input_schema']['required']
            for field in required:
                arguments = {
                    key: value
                    for key, value in VALID_ARGUMENTS[tool_name].items()
                    if key != field
                }
                with self.subTest(tool=tool_name, field=field):
                    exception = self.assert_registry_error(
                        InvalidToolArgumentsError,
                        'INVALID_ARGUMENTS',
                        validate_tool_request,
                        self.user,
                        tool_name,
                        arguments,
                    )
                    self.assertIn(field, exception.errors)

    def test_unexpected_arguments_are_rejected_for_every_tool(self):
        for tool_name in EXPECTED_TOOL_DEFINITIONS:
            arguments = {
                **VALID_ARGUMENTS[tool_name],
                'unexpected': True,
            }
            with self.subTest(tool=tool_name):
                exception = self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    tool_name,
                    arguments,
                )
                self.assertIn('unexpected', exception.errors)

    def test_invalid_arguments_error_keeps_safe_message_and_separate_details(self):
        exception = self.assert_registry_error(
            InvalidToolArgumentsError,
            'INVALID_ARGUMENTS',
            validate_tool_request,
            self.user,
            'wifi.set',
            {'enabled': 'yes', 'unexpected': True},
        )

        self.assertEqual(
            exception.message,
            'The supplied tool arguments are invalid.',
        )
        self.assertEqual(str(exception), exception.message)
        self.assertIn('enabled', exception.errors)
        self.assertIn('unexpected', exception.errors)
        self.assertNotIn('enabled', exception.message)
        self.assertNotIn('unexpected', exception.message)
        self.assertNotIn('yes', exception.message)
        self.assertNotIn('Must be a boolean.', exception.message)
        self.assertNotIn('This argument is not allowed.', exception.message)

    def test_enabled_tools_require_actual_booleans(self):
        for tool_name in (
            'wifi.set',
            'mobile_data.set',
            'bluetooth.set',
            'flashlight.set',
        ):
            for value in (True, False):
                with self.subTest(tool=tool_name, value=value):
                    result = validate_tool_request(
                        self.user,
                        tool_name,
                        {'enabled': value},
                    )
                    self.assertEqual(result['arguments'], {'enabled': value})
                    self.assertIs(type(result['arguments']['enabled']), bool)

            for value in (0, 1, 'true', 'false', '', None, [], {}, [True]):
                with self.subTest(tool=tool_name, invalid_value=value):
                    self.assert_registry_error(
                        InvalidToolArgumentsError,
                        'INVALID_ARGUMENTS',
                        validate_tool_request,
                        self.user,
                        tool_name,
                        {'enabled': value},
                    )

    def test_level_tools_require_integers_within_inclusive_range(self):
        for tool_name in ('volume.set', 'brightness.set'):
            for level in (0, 1, 50, 99, 100):
                with self.subTest(tool=tool_name, level=level):
                    result = validate_tool_request(
                        self.user,
                        tool_name,
                        {'level': level},
                    )
                    self.assertEqual(result['arguments'], {'level': level})
                    self.assertIs(type(result['arguments']['level']), int)

            for level in (-1, 101, 1.0, 50.5, 1e2, True, False, '50', None, [50]):
                with self.subTest(tool=tool_name, invalid_level=level):
                    self.assert_registry_error(
                        InvalidToolArgumentsError,
                        'INVALID_ARGUMENTS',
                        validate_tool_request,
                        self.user,
                        tool_name,
                        {'level': level},
                    )

    def test_app_open_requires_valid_android_package_name(self):
        max_length_package = 'a.' + ('b' * 253)
        self.assertEqual(len(max_length_package), 255)

        valid_packages = (
            'com.example.app',
            'a.b',
            'com.example_app.app2',
            'com.Example.App',
            max_length_package,
        )
        for package_name in valid_packages:
            with self.subTest(package_name=package_name):
                result = validate_tool_request(
                    self.user,
                    'app.open',
                    {'package_name': package_name},
                )
                self.assertEqual(
                    result['arguments'],
                    {'package_name': package_name},
                )

        invalid_packages = (
            '',
            'com',
            'com.',
            '.com.example',
            'com..example',
            '1com.example',
            'com.1example',
            'com.example-app',
            'com.example app',
            'com/example',
            ' com.example',
            'com.example ',
            'a.' + ('b' * 254),
            None,
            123,
            True,
            [],
        )
        for package_name in invalid_packages:
            with self.subTest(invalid_package=package_name):
                self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    'app.open',
                    {'package_name': package_name},
                )

    def test_settings_open_accepts_only_supported_sections(self):
        for section in SETTINGS_SECTIONS:
            with self.subTest(section=section):
                result = validate_tool_request(
                    self.user,
                    'settings.open',
                    {'section': section},
                )
                self.assertEqual(result['arguments'], {'section': section})

        for section in (
            'network',
            'Wi-Fi',
            'Device_Info',
            'device info',
            'wifi ',
            '',
            None,
            1,
            True,
            [],
        ):
            with self.subTest(invalid_section=section):
                self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    'settings.open',
                    {'section': section},
                )

    def test_device_info_accepts_only_an_empty_object(self):
        arguments = {}
        result = validate_tool_request(self.user, 'device.info', arguments)

        self.assertEqual(result['arguments'], {})
        self.assertEqual(arguments, {})
        self.assertIsNot(result['arguments'], arguments)

        for invalid_arguments in (
            {'anything': True},
            {'package_name': 'com.example.app'},
        ):
            with self.subTest(arguments=invalid_arguments):
                self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    'device.info',
                    invalid_arguments,
                )

    def test_assistant_stop_validates_mode_and_applies_default(self):
        arguments = {}
        result = validate_tool_request(self.user, 'assistant.stop', arguments)
        self.assertEqual(result['arguments'], {'mode': 'stop'})
        self.assertEqual(arguments, {})
        self.assertIsNot(result['arguments'], arguments)

        for mode in ('stop', 'pause'):
            with self.subTest(mode=mode):
                result = validate_tool_request(
                    self.user,
                    'assistant.stop',
                    {'mode': mode},
                )
                self.assertEqual(result['arguments'], {'mode': mode})

        for mode in ('', 'STOP', 'resume', 'start', None, True, 1, []):
            with self.subTest(invalid_mode=mode):
                self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    'assistant.stop',
                    {'mode': mode},
                )

        for invalid_arguments in (
            {'mode': 'stop', 'extra': True},
            {'extra': True},
        ):
            with self.subTest(arguments=invalid_arguments):
                self.assert_registry_error(
                    InvalidToolArgumentsError,
                    'INVALID_ARGUMENTS',
                    validate_tool_request,
                    self.user,
                    'assistant.stop',
                    invalid_arguments,
                )

    # No-device validation

    def test_validation_without_device_validates_registry_and_schema_only(self):
        result = validate_tool_request(
            self.user,
            'flashlight.set',
            {'enabled': True},
        )

        self.assertEqual(
            set(result.keys()),
            {'type', 'arguments', 'tool', 'device_id', 'capabilities'},
        )
        self.assertEqual(result['type'], 'flashlight.set')
        self.assertEqual(result['arguments'], {'enabled': True})
        self.assertEqual(
            result['tool'],
            {
                'name': 'flashlight.set',
                **EXPECTED_TOOL_DEFINITIONS['flashlight.set'],
            },
        )
        self.assertIsNone(result['device_id'])
        self.assertEqual(result['capabilities'], [])

    # Device ownership and capability availability

    def test_another_users_device_is_rejected_before_capability_checks(self):
        other_device = self.create_device(
            owner=self.other_user,
            identifier='other-device',
            name='Secret Other Device',
        )
        self.create_capability(other_device, 'wifi.set', supported=True)
        other_empty_device = self.create_device(
            owner=self.other_user,
            identifier='other-empty-device',
            name='Other Empty Device',
        )

        for device, tool_name, arguments in (
            (other_device, 'wifi.set', {'enabled': True}),
            (other_device, 'assistant.stop', {}),
            (other_empty_device, 'wifi.set', {'enabled': True}),
        ):
            with self.subTest(device=device.device_identifier, tool=tool_name):
                exception = self.assert_registry_error(
                    ToolAuthorizationError,
                    'PERMISSION_DENIED',
                    validate_tool_request,
                    self.user,
                    tool_name,
                    arguments,
                    device=device,
                )
                self.assertNotIn(device.name, exception.message)
                self.assertNotIn(device.device_identifier, exception.message)

        self.assert_registry_error(
            InvalidToolArgumentsError,
            'INVALID_ARGUMENTS',
            validate_tool_request,
            self.user,
            'wifi.set',
            {'enabled': 'yes'},
            device=other_device,
        )

    def test_unsaved_device_is_rejected(self):
        unsaved_device = Device(
            owner=self.user,
            device_identifier='unsaved-device',
            name='Unsaved Device',
        )

        self.assert_registry_error(
            ToolAuthorizationError,
            'PERMISSION_DENIED',
            validate_tool_request,
            self.user,
            'assistant.stop',
            {},
            device=unsaved_device,
        )

    def test_every_required_capability_must_be_supported_by_owned_device(self):
        required_tools = {
            name: definition
            for name, definition in EXPECTED_TOOL_DEFINITIONS.items()
            if definition['required_capabilities']
        }

        for index, (tool_name, definition) in enumerate(required_tools.items()):
            action = definition['required_capabilities'][0]
            arguments = VALID_ARGUMENTS[tool_name]
            device = self.create_device(
                identifier=f'device-required-{index}',
                name=f'Device {index}',
            )

            with self.subTest(tool=tool_name, state='missing'):
                self.assert_registry_error(
                    ToolCapabilityUnavailableError,
                    'CAPABILITY_UNAVAILABLE',
                    validate_tool_request,
                    self.user,
                    tool_name,
                    arguments,
                    device=device,
                )

            capability = self.create_capability(device, action, supported=False)

            with self.subTest(tool=tool_name, state='unsupported'):
                self.assert_registry_error(
                    ToolCapabilityUnavailableError,
                    'CAPABILITY_UNAVAILABLE',
                    validate_tool_request,
                    self.user,
                    tool_name,
                    arguments,
                    device=device,
                )

            capability.supported = True
            capability.save()

            with self.subTest(tool=tool_name, state='supported'):
                result = validate_tool_request(
                    self.user,
                    tool_name,
                    arguments,
                    device=device,
                )
                self.assertEqual(result['device_id'], device.id)
                self.assertEqual(
                    result['capabilities'],
                    [
                        {
                            'action': action,
                            'execution_mode': 'normal',
                            'details': {},
                        },
                    ],
                )

    def test_mismatched_supported_capability_does_not_satisfy_required_action(self):
        device = self.create_device(identifier='device-mismatch')
        self.create_capability(device, 'wifi.set', supported=True)
        self.create_capability(device, 'app.open', supported=True)

        self.assert_registry_error(
            ToolCapabilityUnavailableError,
            'CAPABILITY_UNAVAILABLE',
            validate_tool_request,
            self.user,
            'flashlight.set',
            {'enabled': True},
            device=device,
        )

    def test_capability_execution_modes_and_details_are_returned(self):
        for index, execution_mode in enumerate(('normal', 'root', 'both')):
            details = {'note': f'mode-{execution_mode}'}
            device = self.create_device(
                identifier=f'device-mode-{index}',
                name=f'Mode Device {index}',
            )
            self.create_capability(
                device,
                'brightness.set',
                supported=True,
                execution_mode=execution_mode,
                details=details,
            )

            with self.subTest(execution_mode=execution_mode):
                result = validate_tool_request(
                    self.user,
                    'brightness.set',
                    {'level': 42},
                    device=device,
                )
                self.assertEqual(result['arguments'], {'level': 42})
                self.assertEqual(result['device_id'], device.id)
                self.assertEqual(
                    result['capabilities'],
                    [
                        {
                            'action': 'brightness.set',
                            'execution_mode': execution_mode,
                            'details': details,
                        },
                    ],
                )

    def test_only_required_capabilities_are_returned(self):
        device = self.create_device(identifier='device-extra-capabilities')
        expected_details = {'hardware': 'camera-led'}
        self.create_capability(
            device,
            'flashlight.set',
            supported=True,
            execution_mode='root',
            details=expected_details,
        )
        self.create_capability(device, 'wifi.set', supported=True)
        self.create_capability(device, 'app.open', supported=True)

        result = validate_tool_request(
            self.user,
            'flashlight.set',
            {'enabled': True},
            device=device,
        )

        self.assertEqual(
            result['capabilities'],
            [
                {
                    'action': 'flashlight.set',
                    'execution_mode': 'root',
                    'details': expected_details,
                },
            ],
        )

    def test_assistant_stop_with_owned_device_requires_no_capability(self):
        device = self.create_device(identifier='device-no-capabilities')
        self.assertEqual(device.capabilities.count(), 0)

        result = validate_tool_request(
            self.user,
            'assistant.stop',
            {},
            device=device,
        )

        self.assertEqual(result['type'], 'assistant.stop')
        self.assertEqual(result['arguments'], {'mode': 'stop'})
        self.assertEqual(result['device_id'], device.id)
        self.assertEqual(result['capabilities'], [])

    # Metadata

    def test_permission_requirements_and_confirmation_flags_match_spec(self):
        tools_by_name = {tool['name']: tool for tool in list_tools()}

        expected_permissions = {
            'app.open': ['app_visibility'],
            'settings.open': ['system_settings'],
            'wifi.set': ['wifi_control'],
            'mobile_data.set': ['mobile_data_control'],
            'bluetooth.set': ['bluetooth_control'],
            'volume.set': ['audio_control'],
            'brightness.set': ['brightness_control'],
            'flashlight.set': ['camera'],
            'device.info': [],
            'assistant.stop': [],
        }
        for tool_name, permissions in expected_permissions.items():
            with self.subTest(tool=tool_name):
                self.assertEqual(
                    tools_by_name[tool_name]['permission_requirements'],
                    permissions,
                )

        confirmation_tools = {
            tool_name
            for tool_name, tool in tools_by_name.items()
            if tool['requires_confirmation']
        }
        self.assertEqual(
            confirmation_tools,
            {'wifi.set', 'mobile_data.set', 'bluetooth.set'},
        )
        self.assertEqual(
            tools_by_name['assistant.stop']['required_capabilities'],
            [],
        )
