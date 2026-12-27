"""Strict argument-schema validation for AUREN tool definitions."""

import copy
import re
from collections.abc import Mapping

from .exceptions import InvalidToolArgumentsError


def _add_error(errors, field, message):
    errors.setdefault(field, []).append(message)


def _validate_property(name, value, schema, errors):
    value_type = schema.get('type')

    if value_type == 'string':
        if not isinstance(value, str):
            _add_error(errors, name, 'Must be a string.')
            return
        if 'minLength' in schema and len(value) < schema['minLength']:
            _add_error(errors, name, f'Must be at least {schema["minLength"]} characters long.')
        if 'maxLength' in schema and len(value) > schema['maxLength']:
            _add_error(errors, name, f'Must be at most {schema["maxLength"]} characters long.')
        pattern = schema.get('pattern')
        if pattern is not None and re.fullmatch(pattern, value) is None:
            _add_error(errors, name, 'Has an invalid format.')
        if 'enum' in schema and value not in schema['enum']:
            _add_error(errors, name, 'Must be one of the allowed values.')
        return

    if value_type == 'boolean':
        if type(value) is not bool:
            _add_error(errors, name, 'Must be a boolean.')
            return
        if 'enum' in schema and value not in schema['enum']:
            _add_error(errors, name, 'Must be one of the allowed values.')
        return

    if value_type == 'integer':
        if type(value) is not int:
            _add_error(errors, name, 'Must be an integer.')
            return
        if 'enum' in schema and value not in schema['enum']:
            _add_error(errors, name, 'Must be one of the allowed values.')
        if 'minimum' in schema and value < schema['minimum']:
            _add_error(errors, name, f'Must be at least {schema["minimum"]}.')
        if 'maximum' in schema and value > schema['maximum']:
            _add_error(errors, name, f'Must be at most {schema["maximum"]}.')
        return

    raise ValueError(f'Unsupported tool schema type: {value_type!r}')


def validate_arguments(schema, arguments):
    """Validate arguments against a strict object schema and apply defaults."""
    if not isinstance(arguments, Mapping):
        raise InvalidToolArgumentsError(
            errors={'arguments': ['Arguments must be a JSON object.']},
        )

    if not isinstance(schema, Mapping) or schema.get('type') != 'object':
        raise ValueError('Tool input schema must describe an object.')

    properties = schema.get('properties', {})
    required = schema.get('required', [])
    errors = {}
    normalized = {}

    for name in arguments:
        if name not in properties:
            _add_error(errors, str(name), 'This argument is not allowed.')

    for name in required:
        if name not in arguments:
            _add_error(errors, name, 'This argument is required.')

    for name, property_schema in properties.items():
        if name in arguments:
            value = arguments[name]
            _validate_property(name, value, property_schema, errors)
            normalized[name] = copy.deepcopy(value)
        elif 'default' in property_schema:
            normalized[name] = copy.deepcopy(property_schema['default'])

    if errors:
        raise InvalidToolArgumentsError(errors=errors)

    return normalized
