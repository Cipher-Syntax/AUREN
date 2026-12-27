"""Typed errors for AUREN's internal tool registry."""


class ToolRegistryError(Exception):
    """Base error for tool registry and validation failures."""

    code = 'TOOL_ERROR'
    default_message = 'The tool request could not be processed.'

    def __init__(self, message=None):
        self.message = message or self.default_message
        super().__init__(self.message)


class AuthenticationRequiredError(ToolRegistryError):
    """Raised when a tool request lacks an authenticated user."""

    code = 'AUTHENTICATION_REQUIRED'
    default_message = 'Authentication is required.'


class ToolNotFoundError(ToolRegistryError):
    """Raised when a requested tool is not registered."""

    code = 'TOOL_NOT_FOUND'
    default_message = 'The requested tool is not registered.'


class InvalidToolArgumentsError(ToolRegistryError):
    """Raised when tool arguments fail strict schema validation."""

    code = 'INVALID_ARGUMENTS'
    default_message = 'The supplied tool arguments are invalid.'

    def __init__(self, errors=None, message=None):
        self.errors = errors or {}
        super().__init__(message=message)


class ToolAuthorizationError(ToolRegistryError):
    """Raised when a user is not authorized to use a device for a tool."""

    code = 'PERMISSION_DENIED'
    default_message = 'You do not have permission to use this device.'


class ToolCapabilityUnavailableError(ToolRegistryError):
    """Raised when an owned device does not support a required capability."""

    code = 'CAPABILITY_UNAVAILABLE'
    default_message = 'The requested tool is not supported by this device.'
