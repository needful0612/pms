from pms.models.permissions import Permission

def create_default_permissions():
    PERMISSION_MAP = {
        "create": "create new resources.",
        "read": "view resource details.",
        "update": "modify existing resources.",
        "delete": "mark a resource as unreadable or remove it.",
        "assign": "assign resources or tasks to other users.",
        "approve": "formally approve a workflow or request.",
        "request_change": "send a request back for modifications.",
        "comment": "add notes or comments to a resource.",
        "tag": "add labels or metadata",
        "archive": "resource read only",
        "restore": "restore resource from read only"
    }
    
    for name, desc in PERMISSION_MAP:
        Permission.objects.get_or_create(name=name, description=desc)