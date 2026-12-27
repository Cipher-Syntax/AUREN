"""Management command for smoke-testing the configured AI provider."""

from django.core.management.base import BaseCommand, CommandError

from apps.ai_engine.exceptions import AIEngineError
from apps.ai_engine.providers.configured_provider import get_configured_provider
from apps.ai_engine.schemas import AIMessage, AIRequest


class Command(BaseCommand):
    help = 'Send a smoke-test message to the configured AI provider.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--message',
            dest='message',
            default='',
            help='Message text to send to the configured AI provider.',
        )

    def handle(self, *args, **options):
        message = options.get('message')
        if not isinstance(message, str) or not message.strip():
            raise CommandError(
                'The --message option is required and must not be blank.'
            )

        try:
            provider = get_configured_provider()
            request = AIRequest(
                messages=[AIMessage(role='user', content=message)]
            )
            response = provider.generate_response(request)
        except AIEngineError as exc:
            raise CommandError(exc.message) from exc

        self.stdout.write(response.content)
