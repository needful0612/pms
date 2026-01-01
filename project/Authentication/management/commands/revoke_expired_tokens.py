from django.core.management.base import BaseCommand
from Authentication.services.TokenManagementService import (
    revoke_expired_refresh_tokens,
)

class Command(BaseCommand):
    help = 'Revoke refresh tokens that had expired.'

    def handle(self, *args, **options):
        try:
            response = revoke_expired_refresh_tokens(None, "127.0.0.1", "system revoke")
            deleted_count = response['token_count']

            self.stdout.write(self.style.SUCCESS(f'Successfully revoked {deleted_count} expired tokens.'))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f'Error: {str(e)}'))