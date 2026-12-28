"""API tests for AUREN device registration and capabilities."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Device, DeviceCapability

User = get_user_model()

DEVICES_URL = '/api/v1/devices/'
REGISTER_URL = '/api/v1/devices/register/'

DEVICE_FIELDS = {
    'id',
    'device_identifier',
    'name',
    'manufacturer',
    'model',
    'android_version',
    'app_version',
    'status',
    'last_seen_at',
    'created_at',
    'updated_at',
}
CAPABILITY_FIELDS = {'action', 'supported', 'execution_mode', 'details'}
FORBIDDEN_FIELDS = ('owner', 'user', 'password', 'token')


def detail_url(device_id):
    return f'/api/v1/devices/{device_id}/'


def capabilities_url(device_id):
    return f'/api/v1/devices/{device_id}/capabilities/'


class DeviceAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='device-owner',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-owner',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def create_device(self, owner=None, identifier='device-1', name='Pixel 8', **extra):
        return Device.objects.create(
            owner=owner or self.user,
            device_identifier=identifier,
            name=name,
            **extra,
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

    def assert_device_fields(self, device_data):
        self.assertEqual(set(device_data.keys()), DEVICE_FIELDS)
        for field in FORBIDDEN_FIELDS:
            self.assertNotIn(field, device_data)

    def assert_capability_fields(self, capabilities):
        for capability in capabilities:
            self.assertEqual(set(capability.keys()), CAPABILITY_FIELDS)
            for field in FORBIDDEN_FIELDS:
                self.assertNotIn(field, capability)

    def capability_payload(self, action='flashlight.set', **overrides):
        capability = {
            'action': action,
            'supported': True,
            'execution_mode': 'normal',
            'details': {},
        }
        capability.update(overrides)
        return capability

    def test_all_endpoints_require_authentication(self):
        calls = [
            ('get', DEVICES_URL, None),
            ('post', REGISTER_URL, {}),
            ('get', detail_url(1), None),
            ('patch', detail_url(1), {}),
            ('get', capabilities_url(1), None),
            ('post', capabilities_url(1), {}),
        ]

        for method, url, payload in calls:
            with self.subTest(method=method, url=url):
                if payload is None:
                    response = getattr(self.client, method)(url)
                else:
                    response = getattr(self.client, method)(url, payload, format='json')
                self.assert_error_envelope(response, status.HTTP_401_UNAUTHORIZED)

    def test_register_creates_device_with_capabilities(self):
        self.authenticate()
        response = self.client.post(
            REGISTER_URL,
            {
                'device_identifier': 'device-1',
                'name': 'Pixel 8',
                'manufacturer': 'Google',
                'model': 'Pixel 8',
                'android_version': '15',
                'app_version': '1.0.0',
                'capabilities': [
                    {
                        'action': 'wifi.set',
                        'supported': False,
                        'execution_mode': 'normal',
                        'details': {},
                    },
                    {
                        'action': 'flashlight.set',
                        'supported': True,
                        'execution_mode': 'normal',
                        'details': {'requires_permission': 'android.permission.CAMERA'},
                    },
                ],
            },
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data['data'].keys()), {'device', 'capabilities'})

        device_data = response.data['data']['device']
        self.assert_device_fields(device_data)
        self.assertEqual(device_data['device_identifier'], 'device-1')
        self.assertEqual(device_data['name'], 'Pixel 8')
        self.assertEqual(device_data['manufacturer'], 'Google')
        self.assertEqual(device_data['status'], 'active')
        self.assertIsNotNone(device_data['last_seen_at'])

        capabilities = response.data['data']['capabilities']
        self.assert_capability_fields(capabilities)
        self.assertEqual([item['action'] for item in capabilities], ['flashlight.set', 'wifi.set'])
        self.assertEqual(
            capabilities[0]['details'],
            {'requires_permission': 'android.permission.CAMERA'},
        )

        device = Device.objects.get(device_identifier='device-1')
        self.assertEqual(device.owner, self.user)
        self.assertEqual(device.capabilities.count(), 2)

    def test_register_defaults_optional_fields(self):
        self.authenticate()
        response = self.client.post(
            REGISTER_URL,
            {'device_identifier': 'device-1', 'name': 'Pixel 8'},
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        device_data = response.data['data']['device']
        self.assert_device_fields(device_data)
        self.assertEqual(device_data['manufacturer'], '')
        self.assertEqual(device_data['model'], '')
        self.assertEqual(device_data['android_version'], '')
        self.assertEqual(device_data['app_version'], '')
        self.assertEqual(device_data['status'], 'active')
        self.assertEqual(response.data['data']['capabilities'], [])

    def test_reregister_updates_existing_device_and_preserves_omitted_fields(self):
        self.authenticate()
        initial = self.client.post(
            REGISTER_URL,
            {
                'device_identifier': 'device-1',
                'name': 'Pixel 8',
                'manufacturer': 'Google',
                'model': 'Pixel 8',
                'android_version': '15',
                'app_version': '1.0.0',
                'status': 'inactive',
                'capabilities': [self.capability_payload()],
            },
            format='json',
        )
        self.assert_success_envelope(initial, status.HTTP_201_CREATED)
        device_id = initial.data['data']['device']['id']
        old_seen = timezone.now() - timedelta(days=1)
        Device.objects.filter(pk=device_id).update(last_seen_at=old_seen)

        update_response = self.client.post(
            REGISTER_URL,
            {'device_identifier': 'device-1', 'name': 'Updated Pixel'},
            format='json',
        )

        self.assert_success_envelope(update_response, status.HTTP_200_OK)
        updated_device = update_response.data['data']['device']
        self.assert_device_fields(updated_device)
        self.assert_capability_fields(update_response.data['data']['capabilities'])
        self.assertEqual(updated_device['id'], device_id)
        self.assertEqual(updated_device['name'], 'Updated Pixel')
        self.assertEqual(updated_device['manufacturer'], 'Google')
        self.assertEqual(updated_device['model'], 'Pixel 8')
        self.assertEqual(updated_device['android_version'], '15')
        self.assertEqual(updated_device['app_version'], '1.0.0')
        self.assertEqual(updated_device['status'], 'inactive')
        self.assertEqual(
            [item['action'] for item in update_response.data['data']['capabilities']],
            ['flashlight.set'],
        )

        device = Device.objects.get(pk=device_id)
        self.assertGreater(device.last_seen_at, old_seen)

        capabilities_response = self.client.post(
            REGISTER_URL,
            {
                'device_identifier': 'device-1',
                'name': 'Updated Pixel',
                'manufacturer': 'Samsung',
                'status': 'active',
                'capabilities': [
                    self.capability_payload('wifi.set', supported=False),
                ],
            },
            format='json',
        )
        self.assert_success_envelope(capabilities_response, status.HTTP_200_OK)
        self.assertEqual(capabilities_response.data['data']['device']['manufacturer'], 'Samsung')
        self.assertEqual(capabilities_response.data['data']['device']['status'], 'active')
        self.assertEqual(
            [item['action'] for item in capabilities_response.data['data']['capabilities']],
            ['wifi.set'],
        )
        self.assertEqual(
            list(DeviceCapability.objects.filter(device=device).values_list('action', flat=True)),
            ['wifi.set'],
        )

    def test_register_rejects_another_users_device_identifier(self):
        foreign_device = self.create_device(
            owner=self.other_user,
            identifier='owned-device',
            name='Secret Device',
        )
        self.authenticate()

        response = self.client.post(
            REGISTER_URL,
            {'device_identifier': 'owned-device', 'name': 'Hijacked Device'},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error']['code'], 'DEVICE_IDENTIFIER_CONFLICT')
        self.assertEqual(
            response.data['error']['message'],
            'Device identifier is already registered.',
        )
        self.assertEqual(set(response.data['error'].keys()), {'code', 'message'})
        self.assertNotIn('Secret Device', str(response.data))
        self.assertNotIn('owned-device', str(response.data))
        self.assertNotIn(str(foreign_device.id), str(response.data))

        device = Device.objects.get(device_identifier='owned-device')
        self.assertEqual(device.owner, self.other_user)
        self.assertEqual(device.name, 'Secret Device')

    def test_register_rejects_invalid_device_fields(self):
        self.authenticate()
        invalid_payloads = [
            {'name': 'Pixel 8'},
            {'device_identifier': 'device-1'},
            {'device_identifier': '   ', 'name': 'Pixel 8'},
            {'device_identifier': 'device-1', 'name': '   '},
            {'device_identifier': 'device-1', 'name': 'Pixel 8', 'status': 'unknown'},
            {'device_identifier': 'device-1', 'name': 'Pixel 8', 'owner': self.user.id},
            {'device_identifier': 'device-1', 'name': 'Pixel 8', 'id': 99},
            {'device_identifier': 'device-1', 'name': 'Pixel 8', 'capabilities': 'invalid'},
        ]

        for index, payload in enumerate(invalid_payloads):
            if 'device_identifier' in payload and payload['device_identifier'].strip():
                payload = {**payload, 'device_identifier': f'device-invalid-{index}'}
            with self.subTest(payload=payload):
                response = self.client.post(REGISTER_URL, payload, format='json')
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(Device.objects.exists())

    def test_register_rejects_invalid_capabilities(self):
        self.authenticate()
        invalid_capabilities = [
            [self.capability_payload('Flashlight.Set')],
            [self.capability_payload('flashlight..set')],
            [self.capability_payload('flashlight.set', execution_mode='system')],
            [self.capability_payload('flashlight.set', supported='not-a-boolean')],
            [self.capability_payload('flashlight.set', details=[])],
            [self.capability_payload('flashlight.set', details=None)],
            [self.capability_payload('flashlight.set', unexpected=True)],
            [
                self.capability_payload('flashlight.set'),
                self.capability_payload('flashlight.set', supported=False),
            ],
        ]

        for index, capabilities in enumerate(invalid_capabilities):
            with self.subTest(capabilities=capabilities):
                response = self.client.post(
                    REGISTER_URL,
                    {
                        'device_identifier': f'device-invalid-{index}',
                        'name': 'Pixel 8',
                        'capabilities': capabilities,
                    },
                    format='json',
                )
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(Device.objects.exists())

    def test_list_devices_scoped_to_authenticated_user(self):
        first = self.create_device(identifier='device-1', name='First')
        second = self.create_device(identifier='device-2', name='Second')
        self.create_device(
            owner=self.other_user,
            identifier='other-device',
            name='Other',
        )
        self.authenticate()

        response = self.client.get(DEVICES_URL)

        self.assert_success_envelope(response, status.HTTP_200_OK)
        devices = response.data['data']['devices']
        self.assertEqual([item['id'] for item in devices], [first.id, second.id])
        self.assertEqual([item['device_identifier'] for item in devices], ['device-1', 'device-2'])
        for item in devices:
            self.assert_device_fields(item)

    def test_list_devices_returns_empty_list(self):
        self.authenticate()

        response = self.client.get(DEVICES_URL)

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['devices'], [])

    def test_retrieve_owned_device_and_404_for_other_user(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        other_device = self.create_device(
            owner=self.other_user,
            identifier='other-device',
            name='Other',
        )
        self.authenticate()

        own_response = self.client.get(detail_url(device.id))
        self.assert_success_envelope(own_response, status.HTTP_200_OK)
        self.assert_device_fields(own_response.data['data']['device'])
        self.assertEqual(own_response.data['data']['device']['id'], device.id)

        other_response = self.client.get(detail_url(other_device.id))
        self.assert_error_envelope(other_response, status.HTTP_404_NOT_FOUND)

        missing_response = self.client.get(detail_url(999999))
        self.assert_error_envelope(missing_response, status.HTTP_404_NOT_FOUND)

    def test_patch_updates_allowed_fields_without_changing_last_seen_at(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        old_seen = timezone.now() - timedelta(days=1)
        Device.objects.filter(pk=device.pk).update(last_seen_at=old_seen)
        self.authenticate()

        response = self.client.patch(
            detail_url(device.id),
            {
                'name': 'Updated Pixel',
                'manufacturer': 'Google',
                'model': 'Pixel 9',
                'android_version': '16',
                'app_version': '1.1.0',
                'status': 'inactive',
            },
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_200_OK)
        data = response.data['data']['device']
        self.assert_device_fields(data)
        self.assertEqual(data['name'], 'Updated Pixel')
        self.assertEqual(data['manufacturer'], 'Google')
        self.assertEqual(data['model'], 'Pixel 9')
        self.assertEqual(data['android_version'], '16')
        self.assertEqual(data['app_version'], '1.1.0')
        self.assertEqual(data['status'], 'inactive')

        device.refresh_from_db()
        self.assertEqual(device.last_seen_at, old_seen)

    def test_patch_rejects_restricted_unknown_and_invalid_fields(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        self.authenticate()
        invalid_payloads = [
            {'device_identifier': 'new-device'},
            {'owner': self.other_user.id},
            {'id': 999},
            {'last_seen_at': timezone.now().isoformat()},
            {'created_at': timezone.now().isoformat()},
            {'capabilities': []},
            {'unexpected': 'value'},
            {'name': '   '},
            {'status': 'bogus'},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.patch(
                    detail_url(device.id),
                    payload,
                    format='json',
                )
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        device.refresh_from_db()
        self.assertEqual(device.device_identifier, 'device-1')
        self.assertEqual(device.owner, self.user)
        self.assertEqual(device.name, 'Pixel 8')

    def test_patch_other_users_device_returns_404(self):
        other_device = self.create_device(
            owner=self.other_user,
            identifier='other-device',
            name='Other',
        )
        self.authenticate()

        response = self.client.patch(
            detail_url(other_device.id),
            {'name': 'Changed'},
            format='json',
        )

        self.assert_error_envelope(response, status.HTTP_404_NOT_FOUND)
        other_device.refresh_from_db()
        self.assertEqual(other_device.name, 'Other')

    def test_retrieve_capabilities(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        DeviceCapability.objects.create(
            device=device,
            action='wifi.set',
            supported=False,
            execution_mode='normal',
            details={},
        )
        DeviceCapability.objects.create(
            device=device,
            action='flashlight.set',
            supported=True,
            execution_mode='root',
            details={'requires_permission': 'android.permission.CAMERA'},
        )
        empty_device = self.create_device(identifier='device-2', name='Empty')
        self.authenticate()

        response = self.client.get(capabilities_url(device.id))
        self.assert_success_envelope(response, status.HTTP_200_OK)
        capabilities = response.data['data']['capabilities']
        self.assert_capability_fields(capabilities)
        self.assertEqual(
            [item['action'] for item in capabilities],
            ['flashlight.set', 'wifi.set'],
        )
        self.assertEqual(capabilities[0]['execution_mode'], 'root')
        self.assertEqual(
            capabilities[0]['details'],
            {'requires_permission': 'android.permission.CAMERA'},
        )

        empty_response = self.client.get(capabilities_url(empty_device.id))
        self.assert_success_envelope(empty_response, status.HTTP_200_OK)
        self.assertEqual(empty_response.data['data']['capabilities'], [])

    def test_replace_capabilities_atomically_and_refresh_last_seen_at(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        DeviceCapability.objects.create(
            device=device,
            action='app.open',
            supported=True,
            execution_mode='normal',
            details={},
        )
        old_seen = timezone.now() - timedelta(days=1)
        Device.objects.filter(pk=device.pk).update(last_seen_at=old_seen)
        self.authenticate()

        response = self.client.post(
            capabilities_url(device.id),
            {
                'capabilities': [
                    self.capability_payload('wifi.set', supported=False),
                    self.capability_payload(
                        'flashlight.set',
                        execution_mode='both',
                        details={'requires_permission': 'android.permission.CAMERA'},
                    ),
                ],
            },
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_200_OK)
        capabilities = response.data['data']['capabilities']
        self.assert_capability_fields(capabilities)
        self.assertEqual(
            [item['action'] for item in capabilities],
            ['flashlight.set', 'wifi.set'],
        )
        self.assertEqual(capabilities[0]['execution_mode'], 'both')
        self.assertEqual(
            list(
                DeviceCapability.objects.filter(device=device)
                .order_by('action')
                .values_list('action', flat=True)
            ),
            ['flashlight.set', 'wifi.set'],
        )

        device.refresh_from_db()
        self.assertGreater(device.last_seen_at, old_seen)

        clear_response = self.client.post(
            capabilities_url(device.id),
            {'capabilities': []},
            format='json',
        )
        self.assert_success_envelope(clear_response, status.HTTP_200_OK)
        self.assertEqual(clear_response.data['data']['capabilities'], [])
        self.assertFalse(DeviceCapability.objects.filter(device=device).exists())

    def test_replace_capabilities_rejects_invalid_payloads(self):
        device = self.create_device(identifier='device-1', name='Pixel 8')
        DeviceCapability.objects.create(
            device=device,
            action='app.open',
            supported=True,
            execution_mode='normal',
            details={},
        )
        self.authenticate()
        invalid_payloads = [
            {},
            {'capabilities': 'invalid'},
            {'capabilities': [self.capability_payload('Invalid.Action')]},
            {'capabilities': [self.capability_payload('flashlight.set', execution_mode='system')]},
            {'capabilities': [self.capability_payload('flashlight.set', supported='not-a-boolean')]},
            {'capabilities': [self.capability_payload('flashlight.set', details=['not-object'])]},
            {'capabilities': [self.capability_payload('flashlight.set', details=None)]},
            {'capabilities': [self.capability_payload('flashlight.set', extra=True)]},
            {
                'capabilities': [
                    self.capability_payload('flashlight.set'),
                    self.capability_payload('flashlight.set', supported=False),
                ],
            },
            {'capabilities': [], 'unexpected': True},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    capabilities_url(device.id),
                    payload,
                    format='json',
                )
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(
            list(
                DeviceCapability.objects.filter(device=device).values_list('action', flat=True)
            ),
            ['app.open'],
        )

    def test_capabilities_endpoints_enforce_ownership(self):
        other_device = self.create_device(
            owner=self.other_user,
            identifier='other-device',
            name='Other',
        )
        DeviceCapability.objects.create(
            device=other_device,
            action='app.open',
            supported=True,
            execution_mode='normal',
            details={},
        )
        self.authenticate()

        get_response = self.client.get(capabilities_url(other_device.id))
        self.assert_error_envelope(get_response, status.HTTP_404_NOT_FOUND)

        post_response = self.client.post(
            capabilities_url(other_device.id),
            {'capabilities': []},
            format='json',
        )
        self.assert_error_envelope(post_response, status.HTTP_404_NOT_FOUND)

        self.assertEqual(other_device.capabilities.count(), 1)
