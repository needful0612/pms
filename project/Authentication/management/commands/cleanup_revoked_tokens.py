from django.core.management.base import BaseCommand
from Authentication.services.TokenManagementService import (
    cleanup_revoked_refresh_tokens
)

class Command(BaseCommand):
    help = 'delete refresh tokens that are revoked and has expired for at least 1 day.'

    def handle(self, *args, **options):
        try:
            response = cleanup_revoked_refresh_tokens(None, "127.0.0.1", "system cleanup")
            deleted_count = response['token_count']

            self.stdout.write(self.style.SUCCESS(f'Successfully deleted {deleted_count} tokens that are revoked and has expired for at least 1 day.'))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f'Error: {str(e)}'))