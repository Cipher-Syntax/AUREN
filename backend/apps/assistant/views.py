"""Assistant command API views for AUREN."""

from django.http import Http404
from rest_framework import status
from rest_framework.views import APIView

from apps.ai_engine.exceptions import AIEngineError
from apps.ai_engine.orchestrator import process_user_command
from apps.conversations.models import Conversation
from apps.conversations.serializers import (
    ConversationSerializer,
    MessageSerializer,
)
from apps.devices.models import Device
from apps.tools.exceptions import ToolRegistryError
from common.api import error_response, success_response

from .serializers import AssistantCommandSerializer

AI_ERROR_STATUS_BY_CODE = {
    'AI_PROVIDER_NOT_CONFIGURED': status.HTTP_503_SERVICE_UNAVAILABLE,
    'INVALID_AI_REQUEST': status.HTTP_400_BAD_REQUEST,
    'AI_PROVIDER_ERROR': status.HTTP_502_BAD_GATEWAY,
    'NETWORK_UNAVAILABLE': status.HTTP_503_SERVICE_UNAVAILABLE,
    'OPERATION_TIMEOUT': status.HTTP_504_GATEWAY_TIMEOUT,
}

TOOL_ERROR_STATUS_BY_CODE = {
    'AUTHENTICATION_REQUIRED': status.HTTP_401_UNAUTHORIZED,
    'TOOL_NOT_FOUND': status.HTTP_400_BAD_REQUEST,
    'INVALID_ARGUMENTS': status.HTTP_400_BAD_REQUEST,
    'PERMISSION_DENIED': status.HTTP_403_FORBIDDEN,
    'CAPABILITY_UNAVAILABLE': status.HTTP_422_UNPROCESSABLE_ENTITY,
}


class AssistantCommandView(APIView):
    """Generate and persist an AI response for an authenticated user command."""

    def post(self, request):
        serializer = AssistantCommandSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = process_user_command(
                request.user,
                message=serializer.validated_data['message'],
                conversation_id=serializer.validated_data.get('conversation_id'),
                device_id=serializer.validated_data.get('device_id'),
            )
        except (Conversation.DoesNotExist, Device.DoesNotExist) as exc:
            raise Http404 from exc
        except ToolRegistryError as exc:
            return error_response(
                code=exc.code,
                message=exc.message,
                status_code=TOOL_ERROR_STATUS_BY_CODE.get(
                    exc.code,
                    status.HTTP_500_INTERNAL_SERVER_ERROR,
                ),
            )
        except AIEngineError as exc:
            return error_response(
                code=exc.code,
                message=exc.message,
                status_code=AI_ERROR_STATUS_BY_CODE.get(
                    exc.code,
                    status.HTTP_500_INTERNAL_SERVER_ERROR,
                ),
            )

        return success_response(
            data={
                'conversation': ConversationSerializer(result.conversation).data,
                'user_message': MessageSerializer(result.user_message).data,
                'assistant_message': (
                    MessageSerializer(result.assistant_message).data
                    if result.assistant_message is not None
                    else None
                ),
                'tool_requests': list(result.tool_requests),
            },
            message='Assistant response generated successfully.',
            status_code=status.HTTP_201_CREATED,
        )
