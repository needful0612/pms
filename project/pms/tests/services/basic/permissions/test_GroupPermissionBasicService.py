import uuid
from django.core.exceptions import ObjectDoesNotExist
from datetime import timedelta
from django.test import TestCase

from pms.models import PmsUser
from pms.models.permissions import Permission, GroupPermission
from pms.models import Role, Group
from pms.models import Project, Entity
from pms.services.basic.permissions.GroupPermissionBasicService import GroupPermissionBasicService

class GroupPermissionBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        self.user = PmsUser.objects.create(external_id=self.external_id)
        
        self.project = Project.objects.create(
            entity=Entity.objects.create(
                entity_type="project",
                name="Test Project",
                description="A project for testing",
                owner=self.user
            ),
            status="active",
            estimate_time=100
        )
        
        self.group = Group.objects.create(
            name="Test Group",
            description="A group for testing",
            project=self.project
        )
        
        self.permission = Permission.objects.create(
            name="view",
            description="view entity"
        )
        
        self.group_perm_services = GroupPermissionBasicService()
        
        self.entity_type = "project"
        
    def test_grant_multiple_permissions_by_name_success(self):
        perm2 = Permission.objects.create(name="test_perms2", description="test_perms2")
        perm3 = Permission.objects.create(name="test_perms3", description="test_perms3")
        permission_names = {self.permission.name, "test_perms2", "test_perms3"}
        
        granted_rps = self.group_perm_services.grant_multiple_permissions_by_name(
            group=self.group,
            permission_names=permission_names,
            entity_type=self.entity_type
        )
        
        self.assertEqual(len(granted_rps), 3)
        self.assertEqual(GroupPermission.objects.filter(deleted_at__isnull=True).count(), 3)
        
        found_names = [rp.permission.name for rp in granted_rps]
        self.assertIn(self.permission.name, found_names)
        self.assertIn("test_perms2", found_names)
        self.assertIn("test_perms3", found_names)

    def test_grant_multiple_permissions_atomic_rollback(self):
        permission_names = {self.permission.name, "non_existent_perm"}
        
        initial_count = GroupPermission.objects.count()
        
        with self.assertRaises(ObjectDoesNotExist):
            self.group_perm_services.grant_multiple_permissions_by_name(
                group=self.group,
                permission_names=permission_names,
                entity_type=self.entity_type
            )
        
        self.assertEqual(GroupPermission.objects.count(), initial_count)

    def test_grant_multiple_permissions_with_soft_deleted_restore(self):
        self.group_perm_services.grant_group_permission(
            group=self.group, permission=self.permission, entity_type=self.entity_type
        )
        self.group_perm_services.revoke_group_permission(self.group, self.permission,self.entity_type)
        
        perm_new = Permission.objects.create(name="test_perms4", description="test_perms4")
        permission_names = {self.permission.name, "test_perms4"}
        
        results = self.group_perm_services.grant_multiple_permissions_by_name(
            group=self.group,
            permission_names=permission_names,
            entity_type=self.entity_type
        )
        
        restored_rp = next(rp for rp in results if rp.permission.name == self.permission.name)
        self.assertIsNone(restored_rp.deleted_at)
        
        new_rp = next(rp for rp in results if rp.permission.name == "test_perms4")
        self.assertEqual(new_rp.permission, perm_new)
        self.assertEqual(GroupPermission.objects.filter(deleted_at__isnull=True).count(), 2)
        
    def test_grant_group_permission_success(self):
        gp = self.group_perm_services.grant_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        self.assertIsInstance(gp, GroupPermission)
        self.assertEqual(gp.group, self.group)
        self.assertEqual(gp.permission, self.permission)
        self.assertEqual(gp.entity_type, "project")
        
    def test_read_group_permission_by_id_success(self):
        gp = self.group_perm_services.grant_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        fetched_gp = self.group_perm_services.read_group_permission_by_id(gp.group_permission_id)
        self.assertEqual(fetched_gp, gp)
        
    def test_read_group_permission_by_id_not_found(self):
        with self.assertRaises(ObjectDoesNotExist):
            self.group_perm_services.read_group_permission_by_id(9999)
            
    def test_read_permissions_by_group_success(self):
        gp1 = self.group_perm_services.grant_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        permissions = self.group_perm_services.read_permissions_by_group(self.group)
        self.assertIn(gp1, permissions)
        
    def test_read_permissions_by_group_flat_success(self):
        gp1 = self.group_perm_services.grant_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        flat_perms = self.group_perm_services.read_group_permissions_by_group_flat(self.group)
        self.assertIn(
            {
                'entity_type': 'project',
                'perm': self.permission.name
            },
            list(flat_perms)
        )
        
    def test_revoke_group_permission_success(self):
        gp = self.group_perm_services.grant_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        revoked_gp = self.group_perm_services.revoke_group_permission(
            group=self.group,
            permission=self.permission,
            entity_type="project"
        )
        
        assert revoked_gp is not None
        self.assertIsNotNone(revoked_gp.deleted_at)
        
    def test_revoke_group_permission_by_name_success(self):
        """Test revoking a specific permission using its string name."""
        self.group_perm_services.grant_group_permission(
            group=self.group, 
            permission=self.permission, 
            entity_type=self.entity_type
        )
        
        revoked_gp = self.group_perm_services.revoke_group_permission_by_name(
            group=self.group,
            permission_name=self.permission.name,
            entity_type=self.entity_type
        )
        
        self.assertIsNotNone(revoked_gp.deleted_at)
        active_exists = GroupPermission.objects.filter(
            group=self.group, 
            permission=self.permission, 
            deleted_at__isnull=True
        ).exists()
        self.assertFalse(active_exists)

    def test_revoke_multiple_group_permissions_by_name_success(self):
        """Test revoking several permissions at once by name."""
        p2 = Permission.objects.create(name="edit")
        p3 = Permission.objects.create(name="delete")
        self.group_perm_services.grant_multiple_permissions_by_name(
            group=self.group,
            permission_names=[self.permission.name, "edit", "delete"],
            entity_type=self.entity_type
        )

        revoked_list = self.group_perm_services.revoke_multiple_group_permissions_by_name(
            group=self.group,
            permission_names=[self.permission.name, "edit"],
            entity_type=self.entity_type
        )

        self.assertEqual(len(revoked_list), 2)
        active_count = GroupPermission.objects.filter(
            group=self.group, 
            deleted_at__isnull=True
        ).count()
        self.assertEqual(active_count, 1)

    def test_revoke_group_permission_by_name_not_found(self):
        """Test that revoking a non-existent active permission raises ObjectDoesNotExist."""
        with self.assertRaises(ObjectDoesNotExist):
            self.group_perm_services.revoke_group_permission_by_name(
                group=self.group,
                permission_name="non_existent_permission",
                entity_type=self.entity_type
            )

    def test_grant_group_permission_restores_soft_deleted(self):
        """Test that granting a previously revoked permission restores the existing record."""
        self.group_perm_services.grant_group_permission(
            group=self.group, permission=self.permission, entity_type=self.entity_type
        )
        self.group_perm_services.revoke_group_permission_by_name(
            group=self.group, permission_name=self.permission.name, entity_type=self.entity_type
        )
        
        restored_gp = self.group_perm_services.grant_group_permission(
            group=self.group, permission=self.permission, entity_type=self.entity_type
        )
        
        self.assertIsNone(restored_gp.deleted_at)
        self.assertEqual(GroupPermission.objects.count(), 1)