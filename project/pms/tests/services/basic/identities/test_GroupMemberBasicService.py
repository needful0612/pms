import uuid
from datetime import date, timedelta
from django.test import TestCase
from pms.models import Group, ProjectMember, GroupMember, PmsUser

from pms.services.basic.PmsUserService import PmsUserService
from pms.services.basic.identities.GroupBasicService import GroupBasicService
from pms.services.basic.entities.ProjectBasicService import ProjectBasicService
from pms.services.basic.identities.ProjectMemberBasicService import ProjectMemberBasicService
from pms.services.basic.identities.RoleBasicService import RoleBasicService
from pms.services.basic.identities.GroupMemberBasicService import GroupMemberBasicService


class GroupMemberBasicServiceTests(TestCase):
    def setUp(self):
        self.project_member_service = ProjectMemberBasicService()
        self.group_service = GroupBasicService()
        self.group_member_service = GroupMemberBasicService()
        self.project_member_service = ProjectMemberBasicService()
        self.pms_user_service = PmsUserService()

        self.external_id = uuid.uuid4()
        self.user =  self.pms_user_service.read_or_create_user_by_external_id(external_id=self.external_id)
        self.acting_user = self.user
        
        self.external_id2 = uuid.uuid4()
        self.user2 =  self.pms_user_service.read_or_create_user_by_external_id(external_id=self.external_id2)
        
        self.project_service = ProjectBasicService(acting_user=self.acting_user)
        start = date.today()
        end = start + timedelta(days=10)
        self.project = self.project_service.create_project(
            name="New Project",
            description="desc",
            start_date=start,
            end_date=end,
            estimate_time=8,
        )
        
        self.role_service = RoleBasicService()
        self.role = self.role_service.create_role(
            name="Admin",
            description="Administrator role"
        )
        self.group_a = self.group_service.create_group(
            name='group_a',
            description='group_a description',
            project=self.project,
        )
        self.group_b = self.group_service.create_group(
            name='group_b',
            description='group_b description',
            project=self.project,
        )
        self.member = self.project_member_service.create_project_member(user=self.user, project=self.project, role=self.role)

    def test_create_group_member(self):
        gm = self.group_member_service.create_group_member(group=self.group_a, member=self.member)
        self.assertIsInstance(gm, GroupMember)
        self.assertEqual(gm.group, self.group_a)
        self.assertEqual(gm.member, self.member)

    def test_read_group_member_by_id(self):
        created = GroupMember.objects.create(group=self.group_a, member=self.member)
        read = self.group_member_service.read_group_member_by_group_member_id(created.group_member_id)
        self.assertIsInstance(read, GroupMember)
        self.assertEqual(read.group_member_id, created.group_member_id)

    def test_read_group_member_by_member(self):
        GroupMember.objects.create(group=self.group_a, member=self.member)
        read = self.group_member_service.read_group_member_by_member(self.member)
        self.assertIsInstance(read, GroupMember)
        self.assertEqual(read.member, self.member)
        self.assertEqual(read.group, self.group_a)

    def test_read_group_by_member_and_project_success(self):
        GroupMember.objects.create(group=self.group_a, member=self.member)
        group = self.group_member_service.read_group_by_member_and_project(self.member, self.project)
        self.assertIsInstance(group, Group)
        self.assertEqual(group, self.group_a)
        
    def test_read_group_by_member_and_project_no_group_raises(self):
        with self.assertRaises(Exception):
            self.group_member_service.read_group_by_member_and_project(self.member, self.project)
            
    def test_read_group_by_member_and_project_no_member_raises(self):
        m2 = self.project_member_service.create_project_member(
            self.user2,
            self.project,
            self.role
        )
        with self.assertRaises(Exception):
            self.group_member_service.read_group_by_member_and_project(m2, self.project)

    def test_read_group_members_by_group(self):
        m2 = self.project_member_service.create_project_member(
            self.user2,
            self.project,
            self.role
        )
        GroupMember.objects.create(group=self.group_a, member=self.member)
        GroupMember.objects.create(group=self.group_a, member=m2)
        qs = self.group_member_service.read_group_members_by_group(self.group_a)

        self.assertTrue(hasattr(qs, '__iter__'))
        self.assertEqual(len(list(qs)), 2)

    def test_update_group_member_changes_group(self):
        GroupMember.objects.create(group=self.group_a, member=self.member)
        updated = self.group_member_service.update_group_member(group=self.group_b, member=self.member)
        self.assertIsInstance(updated, GroupMember)
        self.assertEqual(updated.group, self.group_b)

    def test_delete_group_member_returns_instance(self):
        created = GroupMember.objects.create(group=self.group_a, member=self.member)
        deleted = self.group_member_service.delete_group_member(created.group_member_id)
        self.assertEqual(deleted.deleted_at is not None, True)
        self.assertIsInstance(deleted, GroupMember)

    def test_read_nonexistent_raises(self):
        with self.assertRaises(Exception):
            self.group_member_service.read_group_member_by_group_member_id("non-existing-id")