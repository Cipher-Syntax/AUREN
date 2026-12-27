"""Authentication API views for AUREN accounts."""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from common.api import error_response, success_response

from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    RefreshSerializer,
    RegisterSerializer,
    UserSerializer,
    build_tokens_for_user,
)


class RegisterView(APIView):
    """Register a user and return the user plus a token pair."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = build_tokens_for_user(user)
        return success_response(
            data={
                'user': UserSerializer(user).data,
                'tokens': tokens,
            },
            message='Account registered successfully.',
            status_code=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate a user and return the user plus a token pair."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        if user is None:
            return error_response(
                code='AUTHENTICATION_REQUIRED',
                message='Invalid username or password.',
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        tokens = build_tokens_for_user(user)
        return success_response(
            data={
                'user': UserSerializer(user).data,
                'tokens': tokens,
            },
            message='Login successful.',
        )


class RefreshView(APIView):
    """Rotate a refresh token and return a new token pair."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = serializer.validated_data['tokens']
        if tokens is None:
            return error_response(
                code='AUTHENTICATION_REQUIRED',
                message='Invalid or expired refresh token.',
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        return success_response(
            data={
                'tokens': tokens,
            },
            message='Token refreshed successfully.',
        )


class LogoutView(APIView):
    """Blacklist the authenticated user's refresh token."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=None,
            message='Logged out successfully.',
        )
