import uuid
from django.core.exceptions import ObjectDoesNotExist
from datetime import timedelta
from django.test import TestCase

from pms.models import PmsUser
from pms.models.permissions import Permission, MemberPermission
from pms.models.identities import Role, ProjectMember
from pms.models.entities import Project, Entity
from pms.services.basic.permissions.MemberPermissionBasicService import MemberPermissionBasicService

class MemberPermissionBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        self.pms_user = PmsUser.objects.create(external_id=self.external_id)
        
        self.project = Project.objects.create(
            entity=Entity.objects.create(
                entity_type="project",
                name="Test Project",
                description="A project for testing",
                owner=self.pms_user
            ),
            status="active",
            estimate_time=100
        )
        
        self.role = Role.objects.create(
            name="Senior Developer A",
            description="team A senior developer"
        )
        
        self.user = ProjectMember.objects.create(
            user=self.pms_user,
            project=self.project,
            role=self.role
        )
        
        self.permission, created = Permission.objects.get_or_create(name="edit")
        
        self.member_permission_service = MemberPermissionBasicService()
        
    def test_grant_multiple_permissions_by_name_success(self):
        perm2 = Permission.objects.create(name="test_perms2", description="test_perms2")
        perm3 = Permission.objects.create(name="test_perms3", description="test_perms3")
        permission_names = {self.permission.name, "test_perms2", "test_perms3"}
        
        granted_rps = self.member_permission_service.grant_multiple_permissions_by_name(
            member=self.user,
            permission_names=permission_names,
            entity=self.project.entity
        )
        
        self.assertEqual(len(granted_rps), 3)
        self.assertEqual(MemberPermission.objects.filter(deleted_at__isnull=True).count(), 3)
        
        found_names = [rp.permission.name for rp in granted_rps]
        self.assertIn(self.permission.name, found_names)
        self.assertIn("test_perms2", found_names)
        self.assertIn("test_perms3", found_names)

    def test_grant_multiple_permissions_atomic_rollback(self):
        permission_names = {self.permission.name, "non_existent_perm"}
        
        initial_count = MemberPermission.objects.count()
        
        with self.assertRaises(ObjectDoesNotExist):
            self.member_permission_service.grant_multiple_permissions_by_name(
                member=self.user,
                permission_names=permission_names,
                entity=self.project.entity
            )
        
        self.assertEqual(MemberPermission.objects.count(), initial_count)

    def test_grant_multiple_permissions_with_soft_deleted_restore(self):
        self.member_permission_service.grant_member_permission(
            member=self.user, permission=self.permission, entity=self.project.entity
        )
        self.member_permission_service.revoke_member_permission(self.user, self.permission,self.project.entity)
        
        perm_new = Permission.objects.create(name="test_perms4", description="test_perms4")
        permission_names = {self.permission.name, "test_perms4"}
        
        results = self.member_permission_service.grant_multiple_permissions_by_name(
            member=self.user,
            permission_names=permission_names,
            entity=self.project.entity
        )
        
        restored_rp = next(rp for rp in results if rp.permission.name == self.permission.name)
        self.assertIsNone(restored_rp.deleted_at)
        
        new_rp = next(rp for rp in results if rp.permission.name == "test_perms4")
        self.assertEqual(new_rp.permission, perm_new)
        self.assertEqual(MemberPermission.objects.filter(deleted_at__isnull=True).count(), 2)
        
    def test_grant_member_permission_success(self):
        member_permission = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        self.assertIsNotNone(member_permission)
        self.assertEqual(member_permission.member, self.user)
        self.assertEqual(member_permission.permission, self.permission)
        self.assertEqual(member_permission.entity, self.project.entity)

    def test_grant_member_permission_idempotent(self):
        member_permission1 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        member_permission2 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        self.assertEqual(member_permission1.member_permission_id, member_permission2.member_permission_id)
        self.assertEqual(MemberPermission.objects.count(), 1)
        
    def test_read_member_permission_by_id_success(self):
        member_permission = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        fetched_mp = self.member_permission_service.read_member_permission_by_id(member_permission.member_permission_id)
        self.assertEqual(fetched_mp, member_permission)
        
    def test_read_member_permissions_by_member_and_entity_success(self):
        member_permission = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        fetched_mp = self.member_permission_service.read_member_permissions_by_member_and_entity(
            member=self.user,
            entity=self.project.entity
        )
        self.assertEqual(fetched_mp, member_permission)
        
    def test_read_member_permissions_by_member_success(self):
        member_permission1 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        permission2 = Permission.objects.create(
            name="view",
            description="view entity"
        )
        member_permission2 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=permission2,
            entity=self.project.entity
        )
        member_permissions = self.member_permission_service.read_member_permissions_by_member(self.user)
        self.assertIn(member_permission1, member_permissions)
        self.assertIn(member_permission2, member_permissions)
        self.assertEqual(len(member_permissions), 2)
        
    def test_read_member_permissions_by_member_flat_success(self):
        member_permission1 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=self.permission,
            entity=self.project.entity
        )
        permission2 = Permission.objects.create(
            name="view",
            description="view entity"
        )
        member_permission2 = self.member_permission_service.grant_member_permission(
            member=self.user,
            permission=permission2,
            entity=self.project.entity
        )
        self.assertEqual(member_permission1.entity, member_permission2.entity)
        member_permissions = self.member_permission_service.read_member_permissions_by_member_flat(self.user)
        self.assertEqual(len(member_permissions), 2)
        
        target_perm = next(
            (item for item in member_permissions if item['perm'] == "view")
        )
        
        self.assertEqual(target_perm['entity_type'], self.project.entity.entity_type)
        
        self.assertEqual(
            str(target_perm['entity_id']), 
            str(self.project.entity.entity_id)
        )
        
    def test_revoke_member_permission_by_name_success(self):
        self.member_permission_service.grant_member_permission(
            member=self.user, permission=self.permission, entity=self.project.entity
        )
        
        revoked_mp = self.member_permission_service.revoke_member_permission_by_name(
            member=self.user,
            permission_name="edit",
            entity=self.project.entity
        )
        
        self.assertIsNotNone(revoked_mp.deleted_at)
        self.assertFalse(MemberPermission.objects.filter(deleted_at__isnull=True).exists())
        
    def test_revoke_multiple_member_permissions_by_name_success(self):
        p2 = Permission.objects.create(name="delete")
        p3 = Permission.objects.create(name="share")
        self.member_permission_service.grant_multiple_permissions_by_name(
            member=self.user,
            permission_names=["edit", "delete", "share"],
            entity=self.project.entity
        )

        revoked_list = self.member_permission_service.revoke_multiple_member_permissions_by_name(
            member=self.user,
            permission_names=["edit", "delete"],
            entity=self.project.entity
        )

        self.assertEqual(len(revoked_list), 2)
        active_count = MemberPermission.objects.filter(member=self.user, deleted_at__isnull=True).count()
        self.assertEqual(active_count, 1)

    def test_revoke_all_member_permissions_for_entity_success(self):
        p2 = Permission.objects.create(name="delete")
        self.member_permission_service.grant_multiple_permissions_by_name(
            member=self.user,
            permission_names=["edit", "delete"],
            entity=self.project.entity
        )

        count = self.member_permission_service.revoke_all_member_permissions_for_entity(
            member=self.user,
            entity=self.project.entity
        )

        self.assertEqual(count, 2)
        self.assertEqual(MemberPermission.objects.filter(deleted_at__isnull=True).count(), 0)

    def test_revoke_non_existent_permission_raises_error(self):
        with self.assertRaises(ObjectDoesNotExist):
            self.member_permission_service.revoke_member_permission_by_name(
                member=self.user,
                permission_name="non_existent",
                entity=self.project.entity
            )