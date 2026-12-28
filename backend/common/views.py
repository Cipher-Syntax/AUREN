"""Shared backend views."""

from django.http import JsonResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.api import error_payload, success_response


class HealthCheckView(APIView):
    """Unversioned liveness check for the AUREN backend."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return success_response(
            data={
                'status': 'ok',
                'service': 'auren-backend',
            },
            message='AUREN backend is healthy.',
        )


def bad_request(request, exception):
    """Return the standard error envelope for unhandled bad requests."""
    return JsonResponse(
        error_payload(
            code='VALIDATION_ERROR',
            message='The supplied request is invalid.',
        ),
        status=400,
    )


def not_found(request, exception=None):
    """Return the standard error envelope for unresolved routes."""
    return JsonResponse(
        error_payload(
            code='NOT_FOUND',
            message='The requested resource was not found.',
        ),
        status=404,
    )


def server_error(request):
    """Return the standard error envelope for unhandled server errors."""
    return JsonResponse(
        error_payload(
            code='API_ERROR',
            message='The request could not be completed.',
        ),
        status=500,
    )
