from pms.interfaces.permissions.UserInProjectPermisssions import UserInProjectPermissions

from pms.models.identities import ProjectMember, GroupMember, Role, Group
from pms.models.permissions import Permission, RolePermission, GroupPermission, MemberPermission
from pms.models.entities import Entity, Project

from pms.services.basic.permissions.MemberPermissionBasicService import MemberPermissionBasicService
from pms.services.basic.permissions.GroupPermissionBasicService import GroupPermissionBasicService
from pms.services.basic.permissions.RolePermissionBasicService import RolePermissionBasicService

from pms.services.basic.identities.GroupMemberBasicService import GroupMemberBasicService

class PermissionResolutionResolver:
    """
    resolve permissions for user in project
    might add caching and other service later
    """
    def __init__(
        self,
        project_member: ProjectMember,
        project: Project
    ):
        self.project_member = project_member
        self.project = project
        self.group_member_service = GroupMemberBasicService()
        
        self.member_permission_service = MemberPermissionBasicService()
        self.group_permission_service = GroupPermissionBasicService()
        self.role_permission_service = RolePermissionBasicService()

    def resolve_permissions(self) -> UserInProjectPermissions:
        """
        perms inside returned list 
        
        role/group => "entity_type:permission:source"
        e.g. project:view:role, project:edit:group 
        
        member specifeic => "entity:entity_type:entity_id:permission:source"
        e.g. entity:task:uuid():edit:member
        
        :param self: Description
        :return: Description
        :rtype: UserInProjectPermissions
        """
        perms = set()

        # memberperms use project member get permitted entities
        # project member is tied to project so the scope should be limited to what entity is inside project
        # maybe start from role cause role perms cover big category?
        
        role = self.project_member.role
        if role:
            role_perms = self.role_permission_service.read_flat_role_permissions_by_role_flat(role)
            for rp in role_perms:
                perms.add(rp['entity_type'] + ':' + rp['perm'] + ":role")
                
        group: Group = self.group_member_service.read_group_by_member_and_project(
            member=self.project_member,
            project=self.project
        )

        if group:
            group_perms = self.group_permission_service.read_group_permissions_by_group_flat(group)
            for gp in group_perms:
                perms.add(gp['entity_type'] + ':' + gp['perm'] + ":group")
        
        member_perms = self.member_permission_service._get_member_permissions_by_member_flat(
            self.project_member
        )
        for mp in member_perms:
            perms.add('entity:'+ mp['entity_type'] + ':' + mp['entity_id'] + ':' + mp['perm'] + ":member")
        
        return UserInProjectPermissions(
            perms=perms
        )