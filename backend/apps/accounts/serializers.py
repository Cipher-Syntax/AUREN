"""Authentication serializers for AUREN accounts."""

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

MAX_USERNAME_LENGTH = User._meta.get_field('username').max_length
MAX_EMAIL_LENGTH = User._meta.get_field('email').max_length


class UserSerializer(serializers.ModelSerializer):
    """Safe public representation of an AUREN user."""

    class Meta:
        model = User
        fields = ['id', 'username', 'email']
        read_only_fields = ['id', 'username', 'email']


class RegisterSerializer(serializers.Serializer):
    """Validate and create a new user account."""

    username = serializers.CharField(max_length=MAX_USERNAME_LENGTH)
    email = serializers.EmailField(
        max_length=MAX_EMAIL_LENGTH,
        required=False,
        allow_blank=True,
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_username(self, value):
        username_field = User._meta.get_field('username')
        try:
            username_field.run_validators(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('A user with that username already exists.')
        return value

    def validate(self, attrs):
        user = User(
            username=attrs['username'],
            email=attrs.get('email', ''),
        )
        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)}) from exc
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )


class LoginSerializer(serializers.Serializer):
    """Validate username/password credentials."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get('request'),
            username=attrs['username'],
            password=attrs['password'],
        )
        if user is not None and not user.is_active:
            user = None
        attrs['user'] = user
        return attrs


def build_tokens_for_user(user):
    """Return a new access/refresh token pair for the user."""
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


class RefreshSerializer(serializers.Serializer):
    """Validate and rotate a SimpleJWT refresh token."""

    refresh = serializers.CharField(write_only=True)

    def validate(self, attrs):
        token_serializer = TokenRefreshSerializer(data={'refresh': attrs['refresh']})
        try:
            token_serializer.is_valid(raise_exception=True)
        except (TokenError, AuthenticationFailed):
            attrs['tokens'] = None
            return attrs

        token_data = token_serializer.validated_data
        attrs['tokens'] = {
            'access': token_data['access'],
            'refresh': token_data.get('refresh'),
        }
        return attrs


class LogoutSerializer(serializers.Serializer):
    """Validate logout refresh-token ownership and blacklist it."""

    refresh = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            token = RefreshToken(attrs['refresh'])
        except TokenError as exc:
            raise serializers.ValidationError(
                {'refresh': ['Invalid or expired refresh token.']}
            ) from exc

        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            raise AuthenticationFailed('Authentication is required.')

        token_user_id = token.payload.get(api_settings.USER_ID_CLAIM)
        if str(token_user_id) != str(user.id):
            raise PermissionDenied('You do not have permission to perform this action.')

        attrs['refresh_token'] = token
        return attrs

    def create(self, validated_data):
        refresh_token = validated_data['refresh_token']
        refresh_token.blacklist()
        return refresh_token
