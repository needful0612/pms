import uuid
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from django.test import TestCase

from pms.models import Role, Project
from django.db import IntegrityError
from pms.services.basic.identities.RoleBasicService import RoleBasicService

class RoleBasicServiceTests(TestCase):
    def setUp(self):
        self.role_service = RoleBasicService()
        
    def test_create_role_success(self):
        role = self.role_service.create_role(
            name="Admin",
            description="Administrator role"
        )

        assert isinstance(role, Role)
        assert role.name == "Admin"
        assert role.description == "Administrator role"
        
    def test_read_role_success(self):
        role = self.role_service.create_role(
            name="User",
            description="User role"
        )
        read_role = self.role_service.read_role(role.role_id)

        assert read_role.role_id == role.role_id
        assert read_role.name == "User"
        
    def test_read_role_by_name_success(self):
        role = self.role_service.create_role(
            name="Reviewer",
            description="Reviewer"
        )
        read_role = self.role_service.read_role_by_name(role.name)

        assert read_role.role_id == role.role_id
        assert read_role.name == "Reviewer"
        
    def test_update_role_success(self):
        role = self.role_service.create_role(
            name="Guest",
            description="Guest role"
        )
        updated_role = self.role_service.update_role(
            role_id=role.role_id,
            name="Visitor",
            description="Visitor role"
        )

        assert updated_role.role_id == role.role_id
        assert updated_role.name == "Visitor"
        assert updated_role.description == "Visitor role"
        
    def test_delete_role_success(self):
        role = self.role_service.create_role(
            name="Temp",
            description="Temporary role"
        )
        role = self.role_service.delete_role(role.role_id)
        assert role.deleted_at is not None

    