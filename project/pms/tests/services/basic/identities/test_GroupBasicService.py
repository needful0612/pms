import uuid
from datetime import date, timedelta
from django.core.exceptions import ObjectDoesNotExist

from django.test import TestCase
from django.db import IntegrityError

from pms.models.PmsUser import PmsUser

from pms.services.basic.identities.GroupBasicService import GroupBasicService
from pms.services.basic.entities.ProjectBasicService import ProjectBasicService

class RoleBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        user = PmsUser.objects.create(external_id=self.external_id)
        
        self.acting_user = user
        self.project_service = ProjectBasicService(self.acting_user)
        self.group_service = GroupBasicService()
        
        start = date.today()
        end = start + timedelta(days=10)
        self.project = self.project_service.create_project(
            name="Mock Project",
            description="desc",
            start_date=start,
            end_date=end,
            estimate_time=93294,
        )
        
        
    def test_create_group_success(self):
        group_data = {
            'name': 'Test Group',
            'description': 'A group for testing purposes',
            "project": self.project,
        }
        group = self.group_service.create_group(**group_data)
        self.assertIsNotNone(group.group_id)
        self.assertEqual(group.name, group_data['name'])
        self.assertEqual(group.description, group_data['description'])
        
    def test_read_group_success(self):
        group = self.group_service.create_group(
            name='Read Test Group',
            description='Group to test read functionality',
            project=self.project,
        )
        
        fetched_group = self.group_service.read_group(group_id=group.group_id)
        
        self.assertEqual(fetched_group.group_id, group.group_id)
        self.assertEqual(fetched_group.name, group.name)
        self.assertEqual(fetched_group.description, group.description)
        
    def test_update_group_success(self):
        group = self.group_service.create_group(
            name='Initial Group',
            description='Initial description',
            project=self.project,
        )
        
        updated_data = {
            'name': 'Updated Group',
            'description': 'Updated description',
        }
        
        updated_group = self.group_service.update_group(
            group_id=group.group_id,
            **updated_data
        )
        
        self.assertEqual(updated_group.name, updated_data['name'])
        self.assertEqual(updated_group.description, updated_data['description'])
        
    def test_delete_group_success(self):
        group = self.group_service.create_group(
            name='Group to Delete',
            description='This group will be deleted',
            project=self.project,
        )
        
        self.group_service.delete_group(group_id=group.group_id)
        
        with self.assertRaises(Exception):
            self.group_service.read_group(group_id=group.group_id)