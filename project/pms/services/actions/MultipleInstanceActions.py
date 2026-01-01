import uuid
from django.core.exceptions import ObjectDoesNotExist
from datetime import timedelta
from django.test import TestCase

from pms.interfaces.permissions.UserInProjectPermisssions import UserInProjectPermissions

from pms.models import PmsUser
from pms.models.identities import ProjectMember, GroupMember, Role, Group
from pms.models.permissions import Permission, RolePermission, GroupPermission, MemberPermission
from pms.models.entities import Entity, Project

from pms.services.basic.PmsUserService import PmsUserService

from pms.services.basic.entities.ProjectBasicService import ProjectBasicService
from pms.services.basic.entities.PhaseBasicService import PhaseBasicService
from pms.services.basic.entities.TaskBasicService import TaskBasicService

from pms.services.basic.permissions.PermissionBasicService import PermissionBasicService
from pms.services.basic.permissions.MemberPermissionBasicService import MemberPermissionBasicService
from pms.services.basic.permissions.GroupPermissionBasicService import GroupPermissionBasicService
from pms.services.basic.permissions.RolePermissionBasicService import RolePermissionBasicService

from pms.services.basic.identities.RoleBasicService import RoleBasicService
from pms.services.basic.identities.GroupBasicService import GroupBasicService
from pms.services.basic.identities.GroupMemberBasicService import GroupMemberBasicService
from pms.services.basic.identities.ProjectMemberBasicService import ProjectMemberBasicService

class MultipleInstanceActions():
    def __init__(
        self,
        external_id
    ):
        self.pms_user_service = PmsUserService()
        self.pms_user = self.pms_user_service.read_or_create_user_by_external_id(external_id)
    
    """
        expected data:
        data = {
            # 1. pms_user
            "external_id": str(uuid.uuid4()),
            
            # 2. project
            "project_name": "Mars Rover API",
            "project_description": "Mars Rover update",
            "estimate_time": 160,
            "start_date": "2026-01-02",
            "end_date": "2026-12-02",
            
        }
    """
    def create_project_instance_and_assign_owner_role(
        self,
        data
    ):
        pass
    
    