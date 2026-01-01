import uuid
from datetime import date, timedelta

from django.test import TestCase
from django.core.exceptions import ValidationError

from pms.models import PmsUser, Entity, Project
from pms.services.basic.entities.ProjectBasicService import ProjectBasicService


class ProjectBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        user = PmsUser.objects.create(external_id=self.external_id)
        self.acting_user = user
        self.service = ProjectBasicService(acting_user=self.acting_user)

    def test_create_project_success(self):
        start = date.today()
        end = start + timedelta(days=10)
        proj = self.service.create_project(
            name="New Project",
            description="desc",
            start_date=start,
            end_date=end,
            estimate_time=8,
        )

        self.assertIsInstance(proj, Project)
        self.assertIsNotNone(proj.entity)
        self.assertEqual(proj.entity.name, "New Project")
        self.assertEqual(proj.estimate_time, 8)
        self.assertEqual(proj.status, "active")

    def test_create_duplicate_entry_raises(self):
        start = date.today()
        end = start + timedelta(days=10)
        self.service.create_project(
            name="New Project",
            description="desc",
            start_date=start,
            end_date=end,
            estimate_time=8,
        )

        with self.assertRaises(ValidationError):
            self.service.create_project(
                name="New Project",
                description="desc2",
                start_date=start,
                end_date=end,
                estimate_time=10,
            )

    def test_create_start_date_later_than_end_date(self):
        end = date.today()
        start = end + timedelta(days=10)

        with self.assertRaises(ValidationError):
            self.service.create_project(
                name="New Project",
                description="desc",
                start_date=start,
                end_date=end,
                estimate_time=8,
            )

    def test_read_project_success(self):
        e = Entity.objects.create(entity_type='project', name='P1')
        p = Project.objects.create(entity=e, estimate_time=5)
        read = self.service.read_project(p.entity.entity_id)
        self.assertEqual(read.entity.entity_id, p.entity.entity_id)

    def test_update_project_success(self):
        e = Entity.objects.create(entity_type='project', name='Orig')
        p = Project.objects.create(entity=e, estimate_time=10)
        self.service.update_project(
            p.entity.entity_id,
            name="Updated Name",
            estimate_time=20,
        )
        p.refresh_from_db()
        self.assertEqual(p.entity.name, "Updated Name")
        self.assertEqual(p.estimate_time, 20)

    def test_update_project_invalid_field_raises(self):
        e = Entity.objects.create(entity_type='project', name='Orig')
        p = Project.objects.create(entity=e, estimate_time=10)
        with self.assertRaises(Exception):
            self.service.update_project(p.entity.entity_id, non_existent_field="x")

    def test_update_project_status_success(self):
        e = Entity.objects.create(entity_type='project', name='S1')
        p = Project.objects.create(entity=e, estimate_time=1)
        self.service.update_project_status(p.entity.entity_id, "archived")
        p.refresh_from_db()
        self.assertEqual(p.status, "archived")

    def test_update_project_status_invalid_raises(self):
        e = Entity.objects.create(entity_type='project', name='S2')
        p = Project.objects.create(entity=e, estimate_time=1)
        with self.assertRaises(Exception):
            self.service.update_project_status(p.entity.entity_id, "not_a_status")

    def test_delete_project_then_read_raises_deleted_error(self):
        e = Entity.objects.create(entity_type='project', name='ToDel')
        p = Project.objects.create(entity=e, estimate_time=2)
        self.service.delete_project(p.entity.entity_id)
        with self.assertRaises(Exception) as cm:
            self.service.read_project(p.entity.entity_id)
        self.assertIn("does not exist", str(cm.exception).lower())