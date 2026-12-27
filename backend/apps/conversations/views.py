"""Conversation and message API views for AUREN."""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.views import APIView

from common.api import success_response

from .models import Conversation, Message
from .serializers import (
    ConversationCreateSerializer,
    ConversationSerializer,
    MessageCreateSerializer,
    MessageSerializer,
)
from .services import (
    create_conversation,
    create_message,
    delete_conversation,
)


def get_owned_conversation(request, pk):
    """Return a conversation owned by the authenticated user or raise 404."""
    return get_object_or_404(Conversation, pk=pk, owner=request.user)


class ConversationListView(APIView):
    """List or create conversations owned by the authenticated user."""

    def get(self, request):
        conversations = (
            Conversation.objects.filter(owner=request.user)
            .order_by('-updated_at', '-id')
        )
        return success_response(
            data={'conversations': ConversationSerializer(conversations, many=True).data},
        )

    def post(self, request):
        serializer = ConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation = create_conversation(request.user, serializer.validated_data)
        return success_response(
            data={'conversation': ConversationSerializer(conversation).data},
            message='Conversation created successfully.',
            status_code=status.HTTP_201_CREATED,
        )


class ConversationDetailView(APIView):
    """Retrieve or delete an owned conversation."""

    def get(self, request, pk):
        conversation = get_owned_conversation(request, pk)
        return success_response(
            data={'conversation': ConversationSerializer(conversation).data},
        )

    def delete(self, request, pk):
        conversation = get_owned_conversation(request, pk)
        delete_conversation(conversation)
        return success_response(
            data=None,
            message='Conversation deleted successfully.',
        )


class ConversationMessagesView(APIView):
    """Retrieve or append messages to an owned conversation."""

    def get(self, request, pk):
        conversation = get_owned_conversation(request, pk)
        messages = conversation.messages.order_by('created_at', 'id')
        return success_response(
            data={'messages': MessageSerializer(messages, many=True).data},
        )

    def post(self, request, pk):
        conversation = get_owned_conversation(request, pk)
        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = create_message(
            conversation,
            content=serializer.validated_data['content'],
            role=Message.Role.USER,
        )
        return success_response(
            data={'message': MessageSerializer(message).data},
            message='Message created successfully.',
            status_code=status.HTTP_201_CREATED,
        )
