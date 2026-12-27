"""URL routes for AUREN conversations and messages."""

from django.urls import path

from .views import (
    ConversationDetailView,
    ConversationListView,
    ConversationMessagesView,
)

app_name = 'conversations'

urlpatterns = [
    path('', ConversationListView.as_view(), name='list'),
    path('<int:pk>/', ConversationDetailView.as_view(), name='detail'),
    path('<int:pk>/messages/', ConversationMessagesView.as_view(), name='messages'),
]
