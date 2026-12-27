"""Shared API success and error response conventions for AUREN."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


DEFAULT_SUCCESS_MESSAGE = 'Request completed successfully.'

_ERROR_CODES_BY_STATUS = {
    status.HTTP_400_BAD_REQUEST: 'VALIDATION_ERROR',
    status.HTTP_401_UNAUTHORIZED: 'AUTHENTICATION_REQUIRED',
    status.HTTP_403_FORBIDDEN: 'PERMISSION_DENIED',
    status.HTTP_404_NOT_FOUND: 'NOT_FOUND',
    status.HTTP_405_METHOD_NOT_ALLOWED: 'METHOD_NOT_ALLOWED',
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: 'UNSUPPORTED_MEDIA_TYPE',
    status.HTTP_429_TOO_MANY_REQUESTS: 'RATE_LIMIT_EXCEEDED',
}

_ERROR_MESSAGES_BY_STATUS = {
    status.HTTP_400_BAD_REQUEST: 'The supplied request is invalid.',
    status.HTTP_401_UNAUTHORIZED: 'Authentication is required.',
    status.HTTP_403_FORBIDDEN: 'You do not have permission to perform this action.',
    status.HTTP_404_NOT_FOUND: 'The requested resource was not found.',
    status.HTTP_405_METHOD_NOT_ALLOWED: 'This request method is not allowed.',
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: 'The supplied media type is not supported.',
    status.HTTP_429_TOO_MANY_REQUESTS: 'Request rate limit exceeded.',
}


def success_payload(data=None, message=DEFAULT_SUCCESS_MESSAGE):
    """Build the standard AUREN success envelope."""
    return {
        'success': True,
        'data': data,
        'message': message,
    }


def error_payload(code, message):
    """Build the standard AUREN error envelope."""
    return {
        'success': False,
        'error': {
            'code': code,
            'message': message,
        },
    }


def success_response(data=None, message=DEFAULT_SUCCESS_MESSAGE, status_code=status.HTTP_200_OK):
    """Return the standard AUREN success envelope as a DRF response."""
    return Response(success_payload(data=data, message=message), status=status_code)


def error_response(code, message, status_code=status.HTTP_400_BAD_REQUEST):
    """Return the standard AUREN error envelope as a DRF response."""
    return Response(error_payload(code=code, message=message), status=status_code)


def _extract_error_message(detail):
    """Flatten a DRF error detail into a single human-readable message."""
    if isinstance(detail, str):
        return detail
    if isinstance(detail, dict):
        if 'detail' in detail:
            return _extract_error_message(detail['detail'])
        parts = [
            _extract_error_message(value)
            for value in detail.values()
        ]
        return ' '.join(part for part in parts if part)
    if isinstance(detail, (list, tuple)):
        parts = [_extract_error_message(item) for item in detail]
        return ' '.join(part for part in parts if part)
    return str(detail)


def exception_handler(exc, context):
    """Map DRF exceptions to the standard AUREN error envelope."""
    response = drf_exception_handler(exc, context)

    if response is None:
        return None

    status_code = response.status_code
    code = _ERROR_CODES_BY_STATUS.get(status_code, 'API_ERROR')
    message = _ERROR_MESSAGES_BY_STATUS.get(status_code)

    if message is None:
        detail = getattr(exc, 'detail', None)
        if detail is not None:
            message = _extract_error_message(detail)
        else:
            message = _extract_error_message(response.data)

    if not message:
        message = 'The request could not be completed.'

    return error_response(code, message, status_code=status_code)
