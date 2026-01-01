from django.core.management.base import BaseCommand

from pms.models.identities import Role
from pms.services.basic.permissions.PermissionBasicService import PermissionBasicService
from pms.services.basic.identities.RoleBasicService import RoleBasicService
from pms.services.basic.permissions.RolePermissionBasicService import RolePermissionBasicService
"""
this will be later,after permisssion resolution service done
"""
class Command(BaseCommand):
    help = "seed default roles,may add case later.might move to migrations later once case settled."
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.permission_service = PermissionBasicService()
        self.role_service = RoleBasicService()
        self.role_permission_service = RolePermissionBasicService()

    def handle(self, *args, **options):
        owner = self.role_service.create_role(
            name="owner",
            description="all permissions"
        )
        
        management = self.role_service.create_role(
            name="management",
            description="up to phase layer"
        )
        
        contributor = self.role_service.create_role(
            name="contributor",
            description="task layer contributor"
        )
        
        advisor = self.role_service.create_role(
            name="advisor",
            description="read only on project,make advise base on progress"
        )
        
        create = self.permission_service.read_permission_by_name("create")
        read = self.permission_service.read_permission_by_name("read")
        update = self.permission_service.read_permission_by_name("update")
        delete = self.permission_service.read_permission_by_name("delete")
        # interaction
        assign = self.permission_service.read_permission_by_name("assign")
        approve = self.permission_service.read_permission_by_name("approve")
        request_change = self.permission_service.read_permission_by_name("request_change")
        comment = self.permission_service.read_permission_by_name("comment")
        # state
        tag = self.permission_service.read_permission_by_name("tag")
        archive = self.permission_service.read_permission_by_name("archive")
        restore = self.permission_service.read_permission_by_name("restore")
        
        