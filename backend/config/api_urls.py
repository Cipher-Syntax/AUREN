"""Versioned API routes for AUREN, mounted under /api/v1/."""

from django.urls import include, path

urlpatterns = [
    path('assistant/', include('apps.assistant.urls')),
    path('auth/', include('apps.accounts.urls')),
    path('conversations/', include('apps.conversations.urls')),
    path('devices/', include('apps.devices.urls')),
]
