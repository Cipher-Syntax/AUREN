"""URL routes for AUREN device registration and capabilities."""

from django.urls import path

from .views import (
    DeviceCapabilitiesView,
    DeviceDetailView,
    DeviceListView,
    DeviceRegisterView,
)

app_name = 'devices'

urlpatterns = [
    path('', DeviceListView.as_view(), name='list'),
    path('register/', DeviceRegisterView.as_view(), name='register'),
    path('<int:pk>/', DeviceDetailView.as_view(), name='detail'),
    path(
        '<int:pk>/capabilities/',
        DeviceCapabilitiesView.as_view(),
        name='capabilities',
    ),
]
