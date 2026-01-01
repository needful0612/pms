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


class PermissionScenarioIdentityBuilder:
    def __init__(
        self,
        external_id
    ):
        self.pms_user_service = PmsUserService()
        self.pms_user = self.pms_user_service.read_or_create_user_by_external_id(external_id)
        
        self.project_basic_service = ProjectBasicService(self.pms_user)
        self.phase_basic_service = PhaseBasicService(self.pms_user)
        self.task_basic_service = TaskBasicService(self.pms_user)
        
        self.role_service = RoleBasicService()
        self.group_service = GroupBasicService()
        self.group_member_service = GroupMemberBasicService()
        self.project_member_service = ProjectMemberBasicService()
        
        self.permission_service = PermissionBasicService()
        self.member_permission_service = MemberPermissionBasicService()
        self.group_permission_service = GroupPermissionBasicService()
        self.role_permission_service = RolePermissionBasicService()
        
        self.built_user = None
        self.built_project = None
        self.built_member = None
        
    def decompose_scenario_and_build(self, scenario: dict):
        pass