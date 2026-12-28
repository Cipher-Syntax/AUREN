"""API tests for AUREN user authentication."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()

REGISTER_URL = '/api/v1/auth/register/'
LOGIN_URL = '/api/v1/auth/login/'
REFRESH_URL = '/api/v1/auth/refresh/'
LOGOUT_URL = '/api/v1/auth/logout/'


class AuthenticationAPITests(APITestCase):
    password = 'V3ry-Str0ng-Passw0rd!'

    def create_user(self, username='auren-user', email='user@example.com', **extra):
        return User.objects.create_user(
            username=username,
            email=email,
            password=self.password,
            **extra,
        )

    def login(self, username='auren-user', password=None):
        return self.client.post(
            LOGIN_URL,
            {
                'username': username,
                'password': password or self.password,
            },
            format='json',
        )

    def assert_success_envelope(self, response, status_code):
        self.assertEqual(response.status_code, status_code)
        self.assertTrue(response.data['success'])
        self.assertEqual(set(response.data.keys()), {'success', 'data', 'message'})

    def assert_error_envelope(self, response, status_code):
        self.assertEqual(response.status_code, status_code)
        self.assertFalse(response.data['success'])
        self.assertEqual(set(response.data.keys()), {'success', 'error'})
        self.assertEqual(set(response.data['error'].keys()), {'code', 'message'})

    def test_register_returns_user_and_tokens(self):
        response = self.client.post(
            REGISTER_URL,
            {
                'username': 'auren-user',
                'email': 'user@example.com',
                'password': self.password,
            },
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data['data'].keys()), {'user', 'tokens'})
        user_data = response.data['data']['user']
        self.assertEqual(set(user_data.keys()), {'id', 'username', 'email'})
        self.assertEqual(user_data['username'], 'auren-user')
        self.assertEqual(user_data['email'], 'user@example.com')
        self.assertNotIn('password', response.data['data'])
        self.assertNotIn('password', user_data)

        tokens = response.data['data']['tokens']
        self.assertEqual(set(tokens.keys()), {'access', 'refresh'})
        self.assertTrue(tokens['access'])
        self.assertTrue(tokens['refresh'])
        self.assertNotIn(tokens['access'], str(user_data))
        self.assertNotIn(tokens['refresh'], str(user_data))

        user = User.objects.get(username='auren-user')
        self.assertTrue(user.check_password(self.password))
        self.assertNotEqual(user.password, self.password)
        self.assertNotIn(self.password, str(response.data))
        self.assertNotIn(user.password, str(response.data))

    def test_register_allows_blank_email(self):
        response = self.client.post(
            REGISTER_URL,
            {
                'username': 'auren-user',
                'password': self.password,
            },
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(response.data['data']['user']['email'], '')

    def test_register_rejects_duplicate_username(self):
        self.create_user()

        response = self.client.post(
            REGISTER_URL,
            {
                'username': 'auren-user',
                'password': self.password,
            },
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error']['code'], 'VALIDATION_ERROR')

    def test_register_rejects_missing_fields_and_weak_password(self):
        missing_response = self.client.post(
            REGISTER_URL,
            {'username': 'auren-user'},
            format='json',
        )
        self.assert_error_envelope(missing_response, status.HTTP_400_BAD_REQUEST)

        weak_response = self.client.post(
            REGISTER_URL,
            {'username': 'auren-user', 'password': '123'},
            format='json',
        )
        self.assert_error_envelope(weak_response, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(weak_response.data['error']['code'], 'VALIDATION_ERROR')

    def test_login_returns_user_and_tokens(self):
        self.create_user()

        response = self.login()

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertEqual(set(response.data['data'].keys()), {'user', 'tokens'})
        user_data = response.data['data']['user']
        self.assertEqual(set(user_data.keys()), {'id', 'username', 'email'})
        self.assertEqual(user_data['username'], 'auren-user')
        tokens = response.data['data']['tokens']
        self.assertEqual(set(tokens.keys()), {'access', 'refresh'})
        self.assertTrue(tokens['access'])
        self.assertTrue(tokens['refresh'])
        self.assertNotIn(tokens['access'], str(user_data))
        self.assertNotIn(tokens['refresh'], str(user_data))
        user = User.objects.get(username='auren-user')
        self.assertNotIn(self.password, str(response.data))
        self.assertNotIn(user.password, str(response.data))
        self.assertNotIn('password', response.data['data'])

    def test_login_invalid_credentials_returns_generic_error(self):
        self.create_user()

        wrong_password = self.login(password='Wrong-Passw0rd!')
        unknown_user = self.login(username='missing-user')

        self.assert_error_envelope(wrong_password, status.HTTP_401_UNAUTHORIZED)
        self.assert_error_envelope(unknown_user, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(wrong_password.data['error'], unknown_user.data['error'])
        self.assertEqual(
            wrong_password.data['error']['code'],
            'AUTHENTICATION_REQUIRED',
        )
        self.assertEqual(
            wrong_password.data['error']['message'],
            'Invalid username or password.',
        )
        self.assertNotIn('Wrong-Passw0rd!', str(wrong_password.data))
        self.assertNotIn('Wrong-Passw0rd!', wrong_password.content.decode())

    def test_login_rejects_inactive_user(self):
        self.create_user(is_active=False)

        response = self.login()

        self.assert_error_envelope(response, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rotates_and_blacklists_old_token(self):
        self.create_user()
        login_response = self.login()
        old_refresh = login_response.data['data']['tokens']['refresh']

        refresh_response = self.client.post(
            REFRESH_URL,
            {'refresh': old_refresh},
            format='json',
        )

        self.assert_success_envelope(refresh_response, status.HTTP_200_OK)
        self.assertEqual(set(refresh_response.data['data'].keys()), {'tokens'})
        tokens = refresh_response.data['data']['tokens']
        self.assertEqual(set(tokens.keys()), {'access', 'refresh'})
        self.assertTrue(tokens['access'])
        self.assertTrue(tokens['refresh'])
        self.assertNotEqual(tokens['refresh'], old_refresh)
        self.assertNotIn('password', str(refresh_response.data))

        old_response = self.client.post(
            REFRESH_URL,
            {'refresh': old_refresh},
            format='json',
        )
        self.assert_error_envelope(old_response, status.HTTP_401_UNAUTHORIZED)

        new_response = self.client.post(
            REFRESH_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assert_success_envelope(new_response, status.HTTP_200_OK)

    def test_refresh_rejects_missing_and_invalid_tokens(self):
        missing_response = self.client.post(REFRESH_URL, {}, format='json')
        self.assert_error_envelope(missing_response, status.HTTP_400_BAD_REQUEST)

        invalid_response = self.client.post(
            REFRESH_URL,
            {'refresh': 'not-a-valid-token'},
            format='json',
        )
        self.assert_error_envelope(invalid_response, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_authentication(self):
        self.create_user()
        tokens = self.login().data['data']['tokens']

        response = self.client.post(
            LOGOUT_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token(self):
        self.create_user()
        tokens = self.login().data['data']['tokens']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.post(
            LOGOUT_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertIsNone(response.data['data'])

        refresh_response = self.client.post(
            REFRESH_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assert_error_envelope(refresh_response, status.HTTP_401_UNAUTHORIZED)

    def test_logout_rejects_invalid_refresh_token(self):
        self.create_user()
        tokens = self.login().data['data']['tokens']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.post(
            LOGOUT_URL,
            {'refresh': 'not-a-valid-token'},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error']['code'], 'VALIDATION_ERROR')

    def test_logout_rejects_expired_malformed_and_wrong_type_access_tokens(self):
        user = self.create_user()
        tokens = self.login().data['data']['tokens']
        expired_access = AccessToken.for_user(user)
        expired_access.set_exp(lifetime=-timedelta(seconds=1))
        expired_token = str(expired_access)
        cases = [
            ('expired', f'Bearer {expired_token}', expired_token),
            (
                'malformed',
                'Bearer not-a-valid-access-token',
                'not-a-valid-access-token',
            ),
            (
                'refresh-as-access',
                f"Bearer {tokens['refresh']}",
                tokens['refresh'],
            ),
        ]

        for label, header, token in cases:
            with self.subTest(case=label):
                self.client.credentials(HTTP_AUTHORIZATION=header)
                response = self.client.post(
                    LOGOUT_URL,
                    {'refresh': tokens['refresh']},
                    format='json',
                )

                self.assert_error_envelope(
                    response,
                    status.HTTP_401_UNAUTHORIZED,
                )
                self.assertEqual(
                    response.data['error']['code'],
                    'AUTHENTICATION_REQUIRED',
                )
                self.assertNotIn(token, response.content.decode())

    def test_inactive_user_access_token_is_rejected(self):
        user = self.create_user()
        tokens = self.login().data['data']['tokens']
        user.is_active = False
        user.save(update_fields=['is_active'])
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        response = self.client.post(
            LOGOUT_URL,
            {'refresh': tokens['refresh']},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            response.data['error']['code'],
            'AUTHENTICATION_REQUIRED',
        )
        self.assertNotIn(tokens['access'], response.content.decode())

    def test_logout_rejects_another_users_refresh_token(self):
        self.create_user()
        self.create_user(username='other-user', email='other@example.com')
        first_tokens = self.login().data['data']['tokens']
        other_tokens = self.login(username='other-user').data['data']['tokens']

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {first_tokens['access']}")
        response = self.client.post(
            LOGOUT_URL,
            {'refresh': other_tokens['refresh']},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['error']['code'], 'PERMISSION_DENIED')

        other_refresh = self.client.post(
            REFRESH_URL,
            {'refresh': other_tokens['refresh']},
            format='json',
        )
        self.assert_success_envelope(other_refresh, status.HTTP_200_OK)

    def test_public_endpoints_ignore_invalid_authorization_header(self):
        self.create_user()
        self.client.credentials(HTTP_AUTHORIZATION='Bearer not-a-valid-access-token')

        response = self.login()

        self.assert_success_envelope(response, status.HTTP_200_OK)
