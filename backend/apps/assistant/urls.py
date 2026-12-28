"""URL routes for AUREN assistant commands."""

from django.urls import path

from .views import AssistantCommandView

app_name = 'assistant'

urlpatterns = [
    path('command/', AssistantCommandView.as_view(), name='command'),
]
