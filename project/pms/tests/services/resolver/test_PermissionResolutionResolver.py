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

from pms.services.resolver.PermissionResolutionResolver import PermissionResolutionResolver

from pms.tests.builder.PermissionScenarioInitiator import PermissionScenarioInitiator
from pms.tests.builder.PermissionScenarioIdentityBuilder import PermissionScenarioIdentityBuilder

class PermissionResolutionResolverTests(TestCase):
    ESSENTIAL_ENTITY_TYPES = [choice[0] for choice in Entity.ENTITY_TYPE_CHOICES]
    # todo: given owner role upon creation of project
    """
        example initiator data:
        data = {
            # 1. pms_user
            "external_id": str(uuid.uuid4()),
            "display_name": "saber",
            
            # 2. project
            "project_name": "SaberAPI",
            "project_description": "Saber API update",
            "estimate_time": 160,
            "start_date": "2026-01-02",
            "end_date": "2026-12-02",

            # 3. in project identity => in init only assign owner role
            "role": "owner"
        }
    """

    """
        example identity matrix:
        identity_scenario = {
            # WHO
            "identity": {
                "external_id": str(uuid.uuid4()),
                "project_name": "Mars Rover API"
                "role": "Lead Developer",
                "group": "Backend Squad"
            },

            # ROLE
            "role_matrix": [
                ("task", "read"),
                ("phase", "read"),
                ("problem", "read")
            ],

            # GROUP
            "group_matrix": [
                ("task", "update"),
                ("task", "comment")
            ],

            # MEMBER
            "overrides": [
                # (Type, Name/ID, Permission)
                ("task", "Fix Engine Leak", "approve"),
                ("problem", "Critical Fuel Loss", "archive")
            ]
        }
    """
    def setUp(self):
        self.external_id=str(uuid.uuid4())
        self.pms_user_service = PmsUserService()
        self.built_user = self.pms_user_service.read_or_create_user_by_external_id(self.external_id)
        
        self._init_services()
        
    
    def _init_services(self):
        self.project_basic_service = ProjectBasicService(self.built_user)
        self.phase_basic_service = PhaseBasicService(self.built_user)
        self.task_basic_service = TaskBasicService(self.built_user)
        
        self.role_service = RoleBasicService()
        self.group_service = GroupBasicService()
        self.group_member_service = GroupMemberBasicService()
        self.project_member_service = ProjectMemberBasicService()
        
        self.permission_service = PermissionBasicService()
        self.member_permission_service = MemberPermissionBasicService()
        self.group_permission_service = GroupPermissionBasicService()
        self.role_permission_service = RolePermissionBasicService()

    def _init_project_and_setup_owner(self):
        initiator_data = {
            # pms_user
            "external_id": self.external_id,
            "display_name": "saber",
            
            # project
            "project_name": "SaberAPI",
            "project_description": "Saber API update",
            "estimate_time": 160,
            "start_date": "2026-01-02",
            "end_date": "2026-12-02",

            # in project identity => in init only assign owner role
            "role": "owner"
        }
        
        PermissionScenarioInitiator(initiator_data)