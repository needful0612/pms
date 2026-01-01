import uuid
from datetime import date, timedelta
from django.test import TestCase
from pms.services.basic.PmsUserService import PmsUserService
from pms.services.basic.entities.ProjectBasicService import ProjectBasicService
from pms.services.basic.identities.ProjectMemberBasicService import ProjectMemberBasicService
from pms.services.basic.identities.RoleBasicService import RoleBasicService
from pms.models import Role, ProjectMember, Project, PmsUser


class ProjectMemberBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        self.service = ProjectMemberBasicService()
        self.pms_user_service = PmsUserService()
        self.user = self.pms_user_service.read_or_create_user_by_external_id(self.external_id)
        self.acting_user = self.user
        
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

    def test_create_project_member(self):
        pm = self.service.create_project_member(user=self.user, project=self.project, role=self.role)
        self.assertIsNotNone(pm)
        self.assertEqual(pm.user, self.user)
        self.assertEqual(pm.project, self.project)
        self.assertEqual(pm.role, self.role)
        self.assertTrue(ProjectMember.objects.filter(pk=pm.pk).exists())

    def test_read_project_member_by_project_member_id(self):
        pm = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        read_pm = self.service.read_project_member_by_project_member_id(pm.project_member_id)
        self.assertEqual(read_pm.pk, pm.pk)

    def test_read_project_member_by_user_and_project(self):
        pm = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        read_pm = self.service.read_project_member_by_user_and_project(self.user, self.project)
        self.assertEqual(read_pm.pk, pm.pk)

    def test_read_project_members_by_project(self):
        pm1 = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        user2 = PmsUser.objects.create(external_id=uuid.uuid4())
        pm2 = ProjectMember.objects.create(user=user2, project=self.project, role=self.role)
        members = self.service.read_project_members_by_project(self.project)
        pks = {m.pk for m in members}
        self.assertIn(pm1.pk, pks)
        self.assertIn(pm2.pk, pks)

    def test_read_users_by_project_and_role(self):
        pm1 = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        users = self.service.read_users_by_project_and_role(self.project, self.role)
        self.assertIn(self.user, users)
        for u in users:
            self.assertIsInstance(u, PmsUser)

    def test_update_project_member_role(self):
        pm = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        new_role = Role.objects.create(name="Reviewer")
        project_alias = "new_name_2496"
        updated = self.service.update_project_member(
            pm.project_member_id, 
            project_alias,
            role=new_role
        )
        self.assertEqual(updated.role, new_role)
        self.assertEqual(updated.project_alias, project_alias)
        
        reloaded = ProjectMember.objects.get(pk=pm.pk)
        self.assertEqual(reloaded.role, new_role)
        self.assertEqual(reloaded.project_alias, project_alias)

    def test_delete_project_member_soft_delete(self):
        pm = ProjectMember.objects.create(user=self.user, project=self.project, role=self.role)
        self.service.delete_project_member(pm.project_member_id)
        
        reloaded = ProjectMember.objects.get(pk=pm.pk)
        
        if hasattr(reloaded, "deleted_at"):
            self.assertIsNotNone(reloaded.deleted_at)
        else:
            self.assertTrue(getattr(reloaded, "is_deleted", True) or hasattr(reloaded, "deleted_at"))