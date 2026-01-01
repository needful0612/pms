from django.core.exceptions import ObjectDoesNotExist
from datetime import timedelta
from django.test import TestCase

from pms.models.permissions import Permission, RolePermission
from pms.models import Role
from pms.services.basic.permissions.RolePermissionBasicService import RolePermissionBasicService

class RolePermissionBasicServiceTests(TestCase):
    def setUp(self):
        self.permission = Permission.objects.create(
            name="view",
            description="view entity"
        )
        
        self.role = Role.objects.create(
            name="Developer",
            description="Dev"
        )
        
        self.entity_type = "project"
        self.invalid_entity_type = "cat"
        
        self.role_service = RolePermissionBasicService()
        
    def test_grant_multiple_permissions_by_name_success(self):
        perm2 = Permission.objects.create(name="test_perms2", description="test_perms2")
        perm3 = Permission.objects.create(name="test_perms3", description="test_perms3")
        permission_names = {self.permission.name, "test_perms2", "test_perms3"}
        
        granted_rps = self.role_service.grant_multiple_permissions_by_name(
            role=self.role,
            permission_names=permission_names,
            entity_type=self.entity_type
        )
        
        self.assertEqual(len(granted_rps), 3)
        self.assertEqual(RolePermission.objects.filter(deleted_at__isnull=True).count(), 3)
        
        found_names = [rp.permission.name for rp in granted_rps]
        self.assertIn(self.permission.name, found_names)
        self.assertIn("test_perms2", found_names)
        self.assertIn("test_perms3", found_names)

    def test_grant_multiple_permissions_atomic_rollback(self):
        permission_names = {self.permission.name, "non_existent_perm"}
        
        initial_count = RolePermission.objects.count()
        
        with self.assertRaises(ObjectDoesNotExist):
            self.role_service.grant_multiple_permissions_by_name(
                role=self.role,
                permission_names=permission_names,
                entity_type=self.entity_type
            )
        
        self.assertEqual(RolePermission.objects.count(), initial_count)

    def test_grant_multiple_permissions_with_soft_deleted_restore(self):
        self.role_service.grant_role_permission(
            role=self.role, permission=self.permission, entity_type=self.entity_type
        )
        self.role_service.revoke_role_permission_by_name(self.role, self.permission.name, self.entity_type)
        
        perm_new = Permission.objects.create(name="test_perms4", description="test_perms4")
        permission_names = {self.permission.name, "test_perms4"}
        
        results = self.role_service.grant_multiple_permissions_by_name(
            role=self.role,
            permission_names=permission_names,
            entity_type=self.entity_type
        )
        
        restored_rp = next(rp for rp in results if rp.permission.name == self.permission.name)
        self.assertIsNone(restored_rp.deleted_at)
        
        new_rp = next(rp for rp in results if rp.permission.name == "test_perms4")
        self.assertEqual(new_rp.permission, perm_new)
        self.assertEqual(RolePermission.objects.filter(deleted_at__isnull=True).count(), 2)

    def test_grant_role_permission_success(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        self.assertIsNotNone(role_permission)
        self.assertEqual(role_permission.role, self.role)
        self.assertEqual(role_permission.permission, self.permission)
        self.assertEqual(role_permission.entity_type, self.entity_type)

    def test_grant_role_permission_idempotent(self):
        role_permission1 = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        role_permission2 = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        self.assertEqual(role_permission1.role_permission_id, role_permission2.role_permission_id)
        self.assertEqual(RolePermission.objects.count(), 1)
    
    def test_grant_role_permission_invalid_entity_type(self):
        with self.assertRaises(ValueError):
            self.role_service.grant_role_permission(
                role=self.role,
                permission=self.permission,
                entity_type=self.invalid_entity_type
            )
            
    def test_read_role_permission_by_id_success(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        fetched_rp = self.role_service.read_role_permission_by_id(role_permission.role_permission_id)
        self.assertEqual(fetched_rp, role_permission)
    
    def test_read_role_permission_by_role_and_entity_success(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        fetched_rp = self.role_service.read_role_permission_by_role_and_entity(
            role=self.role,
            entity_type=self.entity_type
        )
        self.assertEqual(fetched_rp, role_permission)
        
    def test_read_flat_role_permissions_by_role_success(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        flat_perms = self.role_service.read_flat_role_permissions_by_role_flat(self.role)
        self.assertEqual(len(flat_perms), 1)
        self.assertEqual(flat_perms[0]['entity_type'], role_permission.entity_type)
        self.assertEqual(flat_perms[0]['perm'], self.permission.name)
        
    def test_revoke_role_permission_success(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        revoked_rp = self.role_service.revoke_role_permission_by_name(self.role, self.permission.name, self.entity_type)
        self.assertIsNotNone(revoked_rp.deleted_at)
        with self.assertRaises(ObjectDoesNotExist):
            self.role_service.read_role_permission_by_id(role_permission.role_permission_id)
            
    def test_regrant_soft_deleted_role_permission(self):
        role_permission = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        self.role_service.revoke_role_permission_by_name(self.role, self.permission.name, self.entity_type)
        
        regranted_rp = self.role_service.grant_role_permission(
            role=self.role,
            permission=self.permission,
            entity_type=self.entity_type
        )
        self.assertAlmostEqual(regranted_rp.updated_at, role_permission.updated_at, delta=timedelta(seconds=1))
        self.assertEqual(regranted_rp.role_permission_id, role_permission.role_permission_id)
        self.assertIsNone(regranted_rp.deleted_at)
        
    def test_revoke_multiple_role_permissions_by_name_success(self):
        p2 = Permission.objects.create(name="edit")
        p3 = Permission.objects.create(name="delete")
        self.role_service.grant_multiple_permissions_by_name(
            role=self.role,
            permission_names=["view", "edit", "delete"],
            entity_type=self.entity_type
        )

        revoked_list = self.role_service.revoke_multiple_role_permissions_by_name(
            role=self.role,
            permission_names=["edit", "delete"],
            entity_type=self.entity_type
        )

        self.assertEqual(len(revoked_list), 2)
        for rp in revoked_list:
            self.assertIsNotNone(rp.deleted_at)
        
        active_perms = self.role_service.read_flat_role_permissions_by_role_flat(
            role=self.role
        )
        self.assertEqual(active_perms.count(), 1)
        self.assertEqual(active_perms[0]['perm'], "view")

    def test_revoke_role_permission_by_name_not_found(self):
        with self.assertRaises(ObjectDoesNotExist):
            self.role_service.revoke_role_permission_by_name(
                role=self.role,
                permission_name="edit",
                entity_type=self.entity_type
            )

    def test_revoke_multiple_role_permissions_ignores_already_deleted(self):
        self.role_service.grant_role_permission(
            role=self.role, permission=self.permission, entity_type=self.entity_type
        )
        
        self.role_service.revoke_role_permission_by_name(
            role=self.role, permission_name=self.permission.name, entity_type=self.entity_type
        )

        revoked_list = self.role_service.revoke_multiple_role_permissions_by_name(
            role=self.role,
            permission_names=[self.permission.name],
            entity_type=self.entity_type
        )
        
        self.assertEqual(len(revoked_list), 0)