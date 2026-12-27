"""Device registration and capability API views for AUREN."""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.views import APIView

from common.api import error_response, success_response

from .models import Device
from .serializers import (
    CapabilityReplacementSerializer,
    CapabilitySerializer,
    DeviceRegistrationSerializer,
    DeviceSerializer,
    DeviceUpdateSerializer,
)
from .services import (
    DeviceIdentifierConflict,
    register_device,
    replace_capabilities,
)


def get_owned_device(request, pk):
    """Return a device owned by the authenticated user or raise 404."""
    return get_object_or_404(Device, pk=pk, owner=request.user)


def serialize_device(device):
    return DeviceSerializer(device).data


def serialize_capabilities(capabilities):
    return CapabilitySerializer(capabilities, many=True).data


class DeviceListView(APIView):
    """List the authenticated user's registered devices."""

    def get(self, request):
        devices = Device.objects.filter(owner=request.user).order_by('id')
        return success_response(
            data={'devices': DeviceSerializer(devices, many=True).data},
        )


class DeviceRegisterView(APIView):
    """Register a device or idempotently update the owner's existing device."""

    def post(self, request):
        serializer = DeviceRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            device, created = register_device(request.user, serializer.validated_data)
        except DeviceIdentifierConflict:
            return error_response(
                code='DEVICE_IDENTIFIER_CONFLICT',
                message='Device identifier is already registered.',
                status_code=status.HTTP_409_CONFLICT,
            )

        return success_response(
            data={
                'device': serialize_device(device),
                'capabilities': serialize_capabilities(device.capabilities.all()),
            },
            message='Device registered successfully.' if created else 'Device updated successfully.',
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class DeviceDetailView(APIView):
    """Retrieve or update an owned device."""

    def get(self, request, pk):
        device = get_owned_device(request, pk)
        return success_response(data={'device': serialize_device(device)})

    def patch(self, request, pk):
        device = get_owned_device(request, pk)
        serializer = DeviceUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(device, field, value)
        device.save()
        return success_response(
            data={'device': serialize_device(device)},
            message='Device updated successfully.',
        )


class DeviceCapabilitiesView(APIView):
    """Retrieve or atomically replace an owned device's capabilities."""

    def get(self, request, pk):
        device = get_owned_device(request, pk)
        return success_response(
            data={'capabilities': serialize_capabilities(device.capabilities.all())},
        )

    def post(self, request, pk):
        device = get_owned_device(request, pk)
        serializer = CapabilityReplacementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        capabilities = replace_capabilities(
            device,
            serializer.validated_data['capabilities'],
        )
        return success_response(
            data={'capabilities': serialize_capabilities(capabilities)},
            message='Device capabilities updated successfully.',
        )
