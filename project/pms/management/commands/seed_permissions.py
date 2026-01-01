from django.core.management.base import BaseCommand
from pms.models.permissions import Permission

class Command(BaseCommand):
    """
    use command to seed default permission
    there might be more needed so i don't use migratiomn
    """
    help = 'Seed permission table if needed, filled with default permission as listed below.'

    def handle(self, *args, **options):
        try:
            PERMISSION_MAP = {
                "create": "create new resources.",
                "read": "view resource details.",
                "update": "modify existing resources.",
                "delete": "mark a resource as unreadable for client.",
                # interaction
                "assign": "assign resources or tasks to other users.",
                "approve": "formally approve a workflow or request.",
                "request_change": "send a request back for modifications.",
                "comment": "add notes or comments to a resource.",
                # state
                "tag": "add labels or metadata",
                "archive": "resource read only",
                "restore": "restore resource from read only"
            }
            
            for name, desc in PERMISSION_MAP.items():
                Permission.objects.update_or_create(name=name, description=desc)

            self.stdout.write(self.style.SUCCESS(f'Successfully create default permission.'))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f'Error: {str(e)}'))