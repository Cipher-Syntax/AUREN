from django.db import migrations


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


def _enabled_schema():
    return {
        'type': 'object',
        'properties': {
            'enabled': {
                'type': 'boolean',
            },
        },
        'required': ['enabled'],
        'additionalProperties': False,
    }


def _level_schema():
    return {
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


INITIAL_TOOL_DEFINITIONS = [
    {
        'name': 'app.open',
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
    {
        'name': 'settings.open',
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
    {
        'name': 'wifi.set',
        'description': 'Request a supported Wi-Fi operation.',
        'input_schema': _enabled_schema(),
        'required_capabilities': ['wifi.set'],
        'permission_requirements': ['wifi_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting Wi-Fi enabled state.',
    },
    {
        'name': 'mobile_data.set',
        'description': 'Request a supported mobile-data operation.',
        'input_schema': _enabled_schema(),
        'required_capabilities': ['mobile_data.set'],
        'permission_requirements': ['mobile_data_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting mobile-data enabled state.',
    },
    {
        'name': 'bluetooth.set',
        'description': 'Request a supported Bluetooth operation.',
        'input_schema': _enabled_schema(),
        'required_capabilities': ['bluetooth.set'],
        'permission_requirements': ['bluetooth_control'],
        'requires_confirmation': True,
        'expected_result': 'Reports the resulting Bluetooth enabled state.',
    },
    {
        'name': 'volume.set',
        'description': 'Adjust device volume.',
        'input_schema': _level_schema(),
        'required_capabilities': ['volume.set'],
        'permission_requirements': ['audio_control'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting volume level.',
    },
    {
        'name': 'brightness.set',
        'description': 'Adjust screen brightness.',
        'input_schema': _level_schema(),
        'required_capabilities': ['brightness.set'],
        'permission_requirements': ['brightness_control'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting brightness level.',
    },
    {
        'name': 'flashlight.set',
        'description': 'Enable or disable the flashlight.',
        'input_schema': _enabled_schema(),
        'required_capabilities': ['flashlight.set'],
        'permission_requirements': ['camera'],
        'requires_confirmation': False,
        'expected_result': 'Reports the resulting flashlight enabled state.',
    },
    {
        'name': 'device.info',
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
    {
        'name': 'assistant.stop',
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
]


def seed_initial_tool_definitions(apps, schema_editor):
    ToolDefinition = apps.get_model('tools', 'ToolDefinition')
    for definition in INITIAL_TOOL_DEFINITIONS:
        defaults = {
            key: value
            for key, value in definition.items()
            if key != 'name'
        }
        ToolDefinition.objects.update_or_create(
            name=definition['name'],
            defaults=defaults,
        )


def remove_initial_tool_definitions(apps, schema_editor):
    ToolDefinition = apps.get_model('tools', 'ToolDefinition')
    names = [definition['name'] for definition in INITIAL_TOOL_DEFINITIONS]
    ToolDefinition.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('tools', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(
            seed_initial_tool_definitions,
            remove_initial_tool_definitions,
        ),
    ]
