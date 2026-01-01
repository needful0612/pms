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

class PermissionScenarioInitiator:
    def __init__(
        self,
        data
    ):
        # incoming data,as above
        self.data = data
        # init in system user(project member)
        self.external_id = self.data["external_id"]
        self.pms_user_service = PmsUserService()
        # user = in system identity, project = project, member = in project identity
        self.built_user = self.pms_user_service.read_or_create_user_by_external_id(self.external_id)
        self.built_project = None
        self.built_member = None
        # init services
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
    
    def seed_databse_and_setup_project(self):
        self._setup_default_permissions()
        self._setup_default_roles_and_assign_permissions()
        
        self.built_project = self.project_basic_service.create_project(
            name=self.data['project_name'],
            description=self.data['project_description'],
            estimate_time=self.data['estimate_time'],
            start_date=self.data['start_date'],
            end_date=self.data['end_date'],
        )
        
        self.built_member = self.project_member_service.create_project_member(
            user=self.built_user,
            project=self.built_project,
            role=self.data["role"]
        )
    
    def _setup_default_permissions(self):
        perms = [
            "create",
            "read",
            "update",
            "delete",
            # interaction
            "assign",
            "approve",
            "request_change",
            "comment",
            # state
            "tag",
            "archive",
            "restore",
        ]
        
        for p in perms:
            self.permission_service.create_permission(name=p)
        
    def _setup_default_roles_and_assign_permissions(self):
        role_configs = [
            {
                "name": "owner",
                "description": "Full access to all project entities",
                "grants": [
                    {"type": "project", "perms": ["create", "read", "update", "delete", "archive", "restore"]},
                    {"type": "phase", "perms": ["create", "read", "update", "delete"]},
                    {"type": "task", "perms": ["create", "read", "update", "delete", "assign", "approve"]}
                ]
            },
            {
                "name": "management",
                "description": "Can manage project and phases",
                "grants": [
                    {"type": "project", "perms": ["read", "update"]},
                    {"type": "phase", "perms": ["create", "read", "update"]},
                    {"type": "task", "perms": ["create", "read", "update", "assign"]}
                ]
            },
            {
                "name": "contributor",
                "description": "Task layer worker",
                "grants": [
                    {"type": "project", "perms": ["read"]},
                    {"type": "phase", "perms": ["read"]},
                    {"type": "task", "perms": ["read", "update", "assign", "comment"]}
                ]
            },
            {
                "name": "viewer",
                "description": "Read-only access",
                "grants": [
                    {"type": "project", "perms": ["read"]},
                    {"type": "phase", "perms": ["read"]},
                    {"type": "task", "perms": ["read"]}
                ]
            }
        ]

        for cfg in role_configs:
            role = self.role_service.create_role(
                name=cfg["name"],
                description=cfg["description"]
            )
            
            for grant in cfg["grants"]:
                self.role_permission_service.grant_multiple_permissions_by_name(
                    role=role,
                    permission_names=grant["perms"],
                    entity_type=grant["type"]
                )