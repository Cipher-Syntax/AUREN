"""API tests for AUREN conversations and messages."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Conversation, Message
from .services import create_message

User = get_user_model()

CONVERSATIONS_URL = '/api/v1/conversations/'

CONVERSATION_FIELDS = {'id', 'title', 'created_at', 'updated_at'}
MESSAGE_FIELDS = {'id', 'role', 'content', 'created_at', 'updated_at'}
FORBIDDEN_FIELDS = ('owner', 'user', 'password', 'token')


def detail_url(conversation_id):
    return f'/api/v1/conversations/{conversation_id}/'


def messages_url(conversation_id):
    return f'/api/v1/conversations/{conversation_id}/messages/'


class ConversationAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='conversation-owner',
            password='V3ry-Str0ng-Passw0rd!',
        )
        cls.other_user = User.objects.create_user(
            username='other-conversation-owner',
            password='An0ther-Str0ng-Passw0rd!',
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.user)

    def create_conversation(self, owner=None, title='Conversation', **extra):
        return Conversation.objects.create(
            owner=owner or self.user,
            title=title,
            **extra,
        )

    def create_message(self, conversation, content='Message', role=Message.Role.USER):
        return Message.objects.create(
            conversation=conversation,
            role=role,
            content=content,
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

    def assert_conversation_fields(self, conversation_data):
        self.assertEqual(set(conversation_data.keys()), CONVERSATION_FIELDS)
        for field in FORBIDDEN_FIELDS:
            self.assertNotIn(field, conversation_data)

    def assert_message_fields(self, message_data):
        self.assertEqual(set(message_data.keys()), MESSAGE_FIELDS)
        for field in FORBIDDEN_FIELDS:
            self.assertNotIn(field, message_data)

    def test_all_endpoints_require_authentication(self):
        calls = [
            ('get', CONVERSATIONS_URL),
            ('post', CONVERSATIONS_URL),
            ('get', detail_url(1)),
            ('delete', detail_url(1)),
            ('get', messages_url(1)),
            ('post', messages_url(1)),
        ]

        for method, url in calls:
            with self.subTest(method=method, url=url):
                if method == 'post':
                    response = self.client.post(url, {}, format='json')
                else:
                    response = getattr(self.client, method)(url)
                self.assert_error_envelope(response, status.HTTP_401_UNAUTHORIZED)

    def test_create_conversation_with_title(self):
        self.authenticate()
        response = self.client.post(
            CONVERSATIONS_URL,
            {'title': 'Evening plans'},
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data['data'].keys()), {'conversation'})
        conversation_data = response.data['data']['conversation']
        self.assert_conversation_fields(conversation_data)
        self.assertEqual(conversation_data['title'], 'Evening plans')
        self.assertIsNotNone(conversation_data['created_at'])
        self.assertIsNotNone(conversation_data['updated_at'])

        conversation = Conversation.objects.get(pk=conversation_data['id'])
        self.assertEqual(conversation.owner, self.user)
        self.assertEqual(conversation.title, 'Evening plans')

    def test_create_conversation_defaults_and_validates_title(self):
        self.authenticate()

        omitted_response = self.client.post(CONVERSATIONS_URL, {}, format='json')
        self.assert_success_envelope(omitted_response, status.HTTP_201_CREATED)
        self.assertEqual(
            omitted_response.data['data']['conversation']['title'],
            '',
        )

        blank_response = self.client.post(
            CONVERSATIONS_URL,
            {'title': ''},
            format='json',
        )
        self.assert_success_envelope(blank_response, status.HTTP_201_CREATED)
        self.assertEqual(blank_response.data['data']['conversation']['title'], '')

        initial_count = Conversation.objects.count()
        now = timezone.now().isoformat()
        invalid_payloads = [
            {'title': 'x' * 201},
            {'title': None},
            {'owner': self.user.id},
            {'user': self.user.id},
            {'id': 999},
            {'created_at': now},
            {'updated_at': now},
            {'unexpected': 'value'},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(CONVERSATIONS_URL, payload, format='json')
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(Conversation.objects.count(), initial_count)

    def test_list_conversations_scoped_and_ordered_by_recent_activity(self):
        older = self.create_conversation(title='Older')
        tie_first = self.create_conversation(title='Tie first')
        tie_second = self.create_conversation(title='Tie second')
        newer = self.create_conversation(title='Newer')
        self.create_conversation(owner=self.other_user, title='Other user')

        now = timezone.now()
        tie_time = now - timedelta(hours=2)
        Conversation.objects.filter(pk=older.pk).update(
            updated_at=now - timedelta(days=1),
        )
        Conversation.objects.filter(pk=tie_first.pk).update(updated_at=tie_time)
        Conversation.objects.filter(pk=tie_second.pk).update(updated_at=tie_time)
        Conversation.objects.filter(pk=newer.pk).update(
            updated_at=now - timedelta(minutes=5),
        )
        self.authenticate()

        response = self.client.get(CONVERSATIONS_URL)

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertEqual(set(response.data['data'].keys()), {'conversations'})
        conversations = response.data['data']['conversations']
        self.assertEqual(
            [item['id'] for item in conversations],
            [newer.id, tie_second.id, tie_first.id, older.id],
        )
        for item in conversations:
            self.assert_conversation_fields(item)

    def test_list_conversations_returns_empty_list(self):
        self.authenticate()

        response = self.client.get(CONVERSATIONS_URL)

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['conversations'], [])

    def test_retrieve_owned_conversation_and_404_for_other_or_missing(self):
        conversation = self.create_conversation(title='Owned')
        other_conversation = self.create_conversation(
            owner=self.other_user,
            title='Other',
        )
        self.authenticate()

        own_response = self.client.get(detail_url(conversation.id))
        self.assert_success_envelope(own_response, status.HTTP_200_OK)
        data = own_response.data['data']['conversation']
        self.assert_conversation_fields(data)
        self.assertEqual(data['id'], conversation.id)

        other_response = self.client.get(detail_url(other_conversation.id))
        self.assert_error_envelope(other_response, status.HTTP_404_NOT_FOUND)

        missing_response = self.client.get(detail_url(999999))
        self.assert_error_envelope(missing_response, status.HTTP_404_NOT_FOUND)

    def test_delete_conversation_cascades_messages(self):
        conversation = self.create_conversation(title='Delete me')
        self.create_message(conversation, content='One')
        self.create_message(conversation, content='Two')
        self.authenticate()

        response = self.client.delete(detail_url(conversation.id))

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertIsNone(response.data['data'])
        self.assertFalse(Conversation.objects.filter(pk=conversation.pk).exists())
        self.assertFalse(Message.objects.filter(conversation_id=conversation.id).exists())

    def test_delete_other_users_or_missing_conversation_returns_404(self):
        other_conversation = self.create_conversation(
            owner=self.other_user,
            title='Other',
        )
        other_message = self.create_message(other_conversation, content='Keep')
        self.authenticate()

        other_response = self.client.delete(detail_url(other_conversation.id))
        self.assert_error_envelope(other_response, status.HTTP_404_NOT_FOUND)
        self.assertTrue(
            Conversation.objects.filter(pk=other_conversation.pk).exists(),
        )
        self.assertTrue(Message.objects.filter(pk=other_message.pk).exists())

        missing_response = self.client.delete(detail_url(999999))
        self.assert_error_envelope(missing_response, status.HTTP_404_NOT_FOUND)

    def test_get_messages_returns_empty_list(self):
        conversation = self.create_conversation()
        self.authenticate()

        response = self.client.get(messages_url(conversation.id))

        self.assert_success_envelope(response, status.HTTP_200_OK)
        self.assertEqual(set(response.data['data'].keys()), {'messages'})
        self.assertEqual(response.data['data']['messages'], [])

    def test_get_messages_ordered_by_created_at_then_id(self):
        conversation = self.create_conversation()
        other_conversation = self.create_conversation(title='Other conversation')
        tie_later = self.create_message(conversation, content='Tie lower id')
        oldest = self.create_message(conversation, content='Oldest')
        tie_higher = self.create_message(conversation, content='Tie higher id')
        self.create_message(other_conversation, content='Not included')

        now = timezone.now()
        tie_time = now - timedelta(minutes=1)
        Message.objects.filter(pk=oldest.pk).update(
            created_at=now - timedelta(minutes=3),
        )
        Message.objects.filter(pk=tie_later.pk).update(created_at=tie_time)
        Message.objects.filter(pk=tie_higher.pk).update(created_at=tie_time)
        self.authenticate()

        response = self.client.get(messages_url(conversation.id))

        self.assert_success_envelope(response, status.HTTP_200_OK)
        messages = response.data['data']['messages']
        self.assertEqual(
            [item['id'] for item in messages],
            [oldest.id, tie_later.id, tie_higher.id],
        )
        for item in messages:
            self.assert_message_fields(item)

    def test_post_message_creates_user_message_and_refreshes_conversation(self):
        conversation = self.create_conversation(title='Active conversation')
        newer_conversation = self.create_conversation(title='Newer conversation')
        now = timezone.now()
        old_updated_at = now - timedelta(days=2)
        Conversation.objects.filter(pk=conversation.pk).update(
            updated_at=old_updated_at,
        )
        Conversation.objects.filter(pk=newer_conversation.pk).update(
            updated_at=now - timedelta(days=1),
        )
        self.authenticate()

        before_response = self.client.get(CONVERSATIONS_URL)
        self.assertEqual(
            [item['id'] for item in before_response.data['data']['conversations']],
            [newer_conversation.id, conversation.id],
        )

        response = self.client.post(
            messages_url(conversation.id),
            {'content': 'Hey Auren, turn on the flashlight.'},
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data['data'].keys()), {'message'})
        message_data = response.data['data']['message']
        self.assert_message_fields(message_data)
        self.assertEqual(message_data['role'], 'user')
        self.assertEqual(
            message_data['content'],
            'Hey Auren, turn on the flashlight.',
        )
        message = Message.objects.get(pk=message_data['id'])
        self.assertEqual(message.conversation, conversation)
        self.assertEqual(message.role, Message.Role.USER)

        conversation.refresh_from_db()
        self.assertGreater(conversation.updated_at, old_updated_at)

        after_response = self.client.get(CONVERSATIONS_URL)
        self.assertEqual(
            [item['id'] for item in after_response.data['data']['conversations']],
            [conversation.id, newer_conversation.id],
        )

    def test_post_message_explicit_user_role_preserves_content(self):
        conversation = self.create_conversation()
        content = '  Keep   spacing.\nSecond line.  '
        self.authenticate()

        response = self.client.post(
            messages_url(conversation.id),
            {'role': 'user', 'content': content},
            format='json',
        )

        self.assert_success_envelope(response, status.HTTP_201_CREATED)
        message_data = response.data['data']['message']
        self.assert_message_fields(message_data)
        self.assertEqual(message_data['role'], 'user')
        self.assertEqual(message_data['content'], content)
        self.assertEqual(Message.objects.get(pk=message_data['id']).content, content)

    def test_post_message_rejects_invalid_roles_content_and_unknown_fields(self):
        conversation = self.create_conversation()
        now = timezone.now().isoformat()
        invalid_payloads = [
            {'content': 'hello', 'role': 'assistant'},
            {'content': 'hello', 'role': 'system'},
            {'content': 'hello', 'role': 'tool'},
            {'content': 'hello', 'role': ''},
            {'content': 'hello', 'role': None},
            {'role': 'user'},
            {},
            {'content': ''},
            {'content': '   '},
            {'content': '\n\t '},
            {'content': None},
            {'content': 'hello', 'id': 1},
            {'content': 'hello', 'owner': self.user.id},
            {'content': 'hello', 'user': self.user.id},
            {'content': 'hello', 'conversation': conversation.id},
            {'content': 'hello', 'created_at': now},
            {'content': 'hello', 'updated_at': now},
            {'content': 'hello', 'unexpected': True},
        ]
        self.authenticate()

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    messages_url(conversation.id),
                    payload,
                    format='json',
                )
                self.assert_error_envelope(response, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(Message.objects.filter(conversation=conversation).exists())

    def test_internal_assistant_and_system_messages_are_persisted_and_ordered(self):
        conversation = self.create_conversation()
        user_message = create_message(conversation, content='Hello Auren')
        assistant_message = create_message(
            conversation,
            content='Hello, how can I help?',
            role=Message.Role.ASSISTANT,
        )
        system_message = self.create_message(
            conversation,
            content='System context',
            role=Message.Role.SYSTEM,
        )
        self.authenticate()

        response = self.client.get(messages_url(conversation.id))

        self.assert_success_envelope(response, status.HTTP_200_OK)
        for item in response.data['data']['messages']:
            self.assert_message_fields(item)
        self.assertEqual(
            [item['id'] for item in response.data['data']['messages']],
            [user_message.id, assistant_message.id, system_message.id],
        )
        self.assertEqual(
            [item['role'] for item in response.data['data']['messages']],
            ['user', 'assistant', 'system'],
        )
        self.assertEqual(
            [item['content'] for item in response.data['data']['messages']],
            ['Hello Auren', 'Hello, how can I help?', 'System context'],
        )

    def test_ownership_boundaries_on_list_detail_delete_and_messages(self):
        own_conversation = self.create_conversation(title='Owned')
        other_conversation = self.create_conversation(
            owner=self.other_user,
            title='Private other conversation',
        )
        other_message = self.create_message(
            other_conversation,
            content='Private message',
        )
        self.authenticate()

        list_response = self.client.get(CONVERSATIONS_URL)
        self.assert_success_envelope(list_response, status.HTTP_200_OK)
        self.assertEqual(
            [item['id'] for item in list_response.data['data']['conversations']],
            [own_conversation.id],
        )

        detail_response = self.client.get(detail_url(other_conversation.id))
        self.assert_error_envelope(detail_response, status.HTTP_404_NOT_FOUND)

        messages_response = self.client.get(messages_url(other_conversation.id))
        self.assert_error_envelope(messages_response, status.HTTP_404_NOT_FOUND)
        self.assertNotIn('Private message', str(messages_response.data))

        post_message_response = self.client.post(
            messages_url(other_conversation.id),
            {'content': 'Injected message'},
            format='json',
        )
        self.assert_error_envelope(post_message_response, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            list(
                Message.objects.filter(conversation=other_conversation)
                .values_list('id', 'content'),
            ),
            [(other_message.id, 'Private message')],
        )

        delete_response = self.client.delete(detail_url(other_conversation.id))
        self.assert_error_envelope(delete_response, status.HTTP_404_NOT_FOUND)
        self.assertTrue(
            Conversation.objects.filter(pk=other_conversation.pk).exists(),
        )
        self.assertTrue(Message.objects.filter(pk=other_message.pk).exists())

    def test_messages_for_missing_conversation_return_404(self):
        self.authenticate()

        get_response = self.client.get(messages_url(999999))
        self.assert_error_envelope(get_response, status.HTTP_404_NOT_FOUND)

        post_response = self.client.post(
            messages_url(999999),
            {'content': 'Hello'},
            format='json',
        )
        self.assert_error_envelope(post_response, status.HTTP_404_NOT_FOUND)
