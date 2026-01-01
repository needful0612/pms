import uuid
from datetime import date, timedelta

from django.test import TestCase
from django.core.exceptions import ValidationError

from pms.models import PmsUser, Entity, Project, Phase, Task
from pms.services.basic.entities.TaskBasicService import TaskBasicService


class TaskBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        user = PmsUser.objects.create(external_id=self.external_id)
        self.acting_user = user
        self.service = TaskBasicService(acting_user=self.acting_user)

    def _make_project_and_phase(self):
        e_proj = Entity.objects.create(entity_type='project', name='Proj')
        proj = Project.objects.create(entity=e_proj, estimate_time=1)
        e_phase = Entity.objects.create(entity_type='phase', name='Phase1')
        phase = Phase.objects.create(entity=e_phase, project=proj, estimate_time=1)
        return proj, phase

    def test_create_task_success(self):
        proj, phase = self._make_project_and_phase()
        task = self.service.create_task(
            name="New Task",
            description="desc",
            phase=phase,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=3),
            estimate_time=5,
        )

        self.assertIsInstance(task, Task)
        self.assertIsNotNone(task.entity)
        self.assertEqual(task.entity.name, "New Task")
        self.assertEqual(task.estimate_time, 5)
        self.assertEqual(task.phase.pk, phase.pk)

    def test_create_start_date_later_than_end_date(self):
        end = date.today()
        start = end + timedelta(days=10)
        proj, phase = self._make_project_and_phase()

        with self.assertRaises(ValidationError):
            task = self.service.create_task(
                name="New Task",
                description="desc",
                phase=phase,
                start_date=start,
                end_date=end,
                estimate_time=5,
            )

    #todo: add test for time not witin phase available time

    def test_read_task_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='T1')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=2)
        read = self.service.read_task(t.entity.entity_id)
        self.assertEqual(read.entity.entity_id, t.entity.entity_id)

    def test_read_task_deleted_raises(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='ToDelete')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=2)
        t.entity.soft_delete()

        with self.assertRaises(Exception) as cm:
            self.service.read_task(t.entity.entity_id)
        self.assertIn("deleted", str(cm.exception).lower())

    def test_update_task_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='OrigName')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=3)

        updated = self.service.update_task(
            t.entity.entity_id,
            name="NewTaskName",
            estimate_time=10,
        )

        t.refresh_from_db()
        self.assertEqual(t.entity.name, "NewTaskName")
        self.assertEqual(t.estimate_time, 10)

    def test_update_task_invalid_field_raises(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='Orig')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        with self.assertRaises(Exception):
            self.service.update_task(t.entity.entity_id, non_existent_field="x")

    def test_update_task_status_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='S1')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        updated = self.service.update_task_status(t.entity.entity_id, "archived")
        t.refresh_from_db()
        self.assertEqual(t.status, "archived")

    def test_update_task_status_invalid_raises(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='S2')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        with self.assertRaises(Exception):
            self.service.update_task_status(t.entity.entity_id, "not_a_status")

    def test_archive_task_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='Arch1')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        archived = self.service.archive_task(t.entity.entity_id)
        t.entity.refresh_from_db()
        self.assertFalse(t.entity.is_active)

    def test_restore_task_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='R1', is_active=False)
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        restored = self.service.restore_task(t.entity.entity_id)
        t.entity.refresh_from_db()
        self.assertTrue(t.entity.is_active)

    def test_delete_task_success(self):
        _, phase = self._make_project_and_phase()
        e = Entity.objects.create(entity_type='task', name='D1')
        t = Task.objects.create(entity=e, phase=phase, estimate_time=1)

        self.service.delete_task(t.entity.entity_id)
        t.entity.refresh_from_db()
        self.assertTrue(t.entity.is_deleted)