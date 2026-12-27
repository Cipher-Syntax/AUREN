"""Internal registry services for AUREN tool definitions and validation."""

from apps.devices.models import DeviceCapability

from .exceptions import (
    AuthenticationRequiredError,
    ToolAuthorizationError,
    ToolCapabilityUnavailableError,
    ToolNotFoundError,
)
from .models import ToolDefinition
from .validators import validate_arguments


def serialize_tool_definition(tool):
    """Return the internal representation of a tool definition."""
    return {
        'name': tool.name,
        'description': tool.description,
        'input_schema': tool.input_schema,
        'required_capabilities': tool.required_capabilities,
        'permission_requirements': tool.permission_requirements,
        'requires_confirmation': tool.requires_confirmation,
        'expected_result': tool.expected_result,
    }


def list_tools():
    """List all registered tools ordered by name ascending."""
    tools = ToolDefinition.objects.all().order_by('name')
    return [serialize_tool_definition(tool) for tool in tools]


def validate_tool_request(user, tool_name, arguments, device=None):
    """Validate an internal tool request against the registry and optional device."""
    if user is None or not getattr(user, 'is_authenticated', False):
        raise AuthenticationRequiredError()

    if not isinstance(tool_name, str) or not tool_name:
        raise ToolNotFoundError()

    tool = ToolDefinition.objects.filter(name=tool_name).first()
    if tool is None:
        raise ToolNotFoundError()

    normalized_arguments = validate_arguments(tool.input_schema, arguments)

    matched_capabilities = []
    if device is not None:
        if getattr(device, 'pk', None) is None or device.owner_id != user.id:
            raise ToolAuthorizationError()

        required_capabilities = tool.required_capabilities or []
        if required_capabilities:
            capabilities = list(
                DeviceCapability.objects.filter(
                    device_id=device.pk,
                    action__in=required_capabilities,
                    supported=True,
                ).order_by('action')
            )
            supported_actions = {capability.action for capability in capabilities}
            if any(
                action not in supported_actions
                for action in required_capabilities
            ):
                raise ToolCapabilityUnavailableError()

            matched_capabilities = [
                {
                    'action': capability.action,
                    'execution_mode': capability.execution_mode,
                    'details': capability.details,
                }
                for capability in capabilities
            ]

    return {
        'type': tool.name,
        'arguments': normalized_arguments,
        'tool': serialize_tool_definition(tool),
        'device_id': device.pk if device is not None else None,
        'capabilities': matched_capabilities,
    }
