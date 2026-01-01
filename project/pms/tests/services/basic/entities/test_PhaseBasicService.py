import uuid
from datetime import date, timedelta

from django.test import TestCase
from django.core.exceptions import ValidationError

from pms.models import PmsUser,Entity, Project, Phase
from pms.services.basic.entities.PhaseBasicService import PhaseBasicService


class PhaseBasicServiceTests(TestCase):
    def setUp(self):
        self.external_id = uuid.uuid4()
        user = PmsUser.objects.create(external_id=self.external_id)
        self.acting_user = user
        self.service = PhaseBasicService(acting_user=self.acting_user)

    def test_create_phase_success(self):
        e = Entity.objects.create(entity_type='project', name='P1')
        proj = Project.objects.create(entity=e, estimate_time=10)
        start = date.today()
        end = start + timedelta(days=5)

        phase = self.service.create_phase(
            name="Phase A",
            description="desc",
            project=proj,
            start_date=start,
            end_date=end,
            estimate_time=20,
        )

        self.assertIsInstance(phase, Phase)
        self.assertIsNotNone(phase.entity)
        self.assertEqual(phase.entity.name, "Phase A")
        self.assertEqual(phase.project.pk, proj.pk)

    def test_create_start_date_later_than_end_date(self):
        end = date.today()
        start = end + timedelta(days=10)
        e = Entity.objects.create(entity_type='project', name='P1')
        proj = Project.objects.create(entity=e, estimate_time=10)

        with self.assertRaises(ValidationError):
            phase = self.service.create_phase(
            name="Phase A",
            description="desc",
            project=proj,
            start_date=start,
            end_date=end,
            estimate_time=20,
        )

    def test_create_phase_duplicate_name_raises(self):
        e = Entity.objects.create(entity_type='project', name='P1')
        proj = Project.objects.create(entity=e, estimate_time=10)
        start = date.today()
        end = start + timedelta(days=5)

        self.service.create_phase(
            name="Phase A",
            description="desc",
            project=proj,
            start_date=start,
            end_date=end,
            estimate_time=20,
        )

        with self.assertRaises(ValidationError):
            self.service.create_phase(
                name="Phase A",
                description="desc2",
                project=proj,
                start_date=start,
                end_date=end,
                estimate_time=15,
            )

    def test_create_phase_dates_outside_project_raises(self):
        e = Entity.objects.create(entity_type='project', name='P1')
        proj = Project.objects.create(entity=e, estimate_time=10, start_date=date.today(), end_date=date.today() + timedelta(days=10))
        start = date.today() - timedelta(days=5)
        end = date.today() + timedelta(days=15)

        with self.assertRaises(ValidationError):
            phase = self.service.create_phase(
                name="Phase A",
                description="desc",
                project=proj,
                start_date=start,
                end_date=end,
                estimate_time=20,
            )

    def test_read_phase_success(self):
        e = Entity.objects.create(entity_type='phase', name='Ph1')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=2)

        read = self.service.read_phase(ph.entity.entity_id)
        self.assertEqual(read.entity.entity_id, ph.entity.entity_id)

    def test_read_phase_deleted_raises(self):
        e = Entity.objects.create(entity_type='phase', name='ToDelete')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj2'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=2)

        ph.entity.soft_delete()

        with self.assertRaises(Exception) as cm:
            self.service.read_phase(ph.entity.entity_id)
        self.assertIn("deleted", str(cm.exception).lower())

    def test_update_phase_success(self):
        e = Entity.objects.create(entity_type='phase', name='OrigName')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj3'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=5)

        self.service.update_phase(
            ph.entity.entity_id,
            name="NewPhaseName",
            estimate_time=12,
        )

        ph.refresh_from_db()
        self.assertEqual(ph.entity.name, "NewPhaseName")
        self.assertEqual(ph.estimate_time, 12)

    def test_update_phase_invalid_field_raises(self):
        e = Entity.objects.create(entity_type='phase', name='Orig')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj4'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=3)

        with self.assertRaises(Exception):
            self.service.update_phase(ph.entity.entity_id, non_existent_field="x")

    def test_update_phase_status_success(self):
        e = Entity.objects.create(entity_type='phase', name='S1')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj5'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=1)

        self.service.update_phase_status(ph.entity.entity_id, "archived")
        ph.refresh_from_db()
        self.assertEqual(ph.status, "archived")

    def test_update_phase_status_invalid_raises(self):
        e = Entity.objects.create(entity_type='phase', name='S2')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj6'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=1)

        with self.assertRaises(Exception):
            self.service.update_phase_status(ph.entity.entity_id, "not_a_status")

    def test_archive_phase_success(self):
        e = Entity.objects.create(entity_type='phase', name='Arch1')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj7'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=1)

        self.service.archive_phase(ph.entity.entity_id)
        ph.refresh_from_db()
        self.assertEqual(ph.status, "archived")

    def test_restore_phase_success(self):
        e = Entity.objects.create(entity_type='phase', name='R1')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj8'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=1)

        restored = self.service.restore_phase(ph.entity.entity_id)
        ph.refresh_from_db()
        self.assertTrue(ph.entity.is_active)

    def test_delete_phase_success(self):
        e = Entity.objects.create(entity_type='phase', name='D1')
        p = Project.objects.create(entity=Entity.objects.create(entity_type='project', name='Proj9'), estimate_time=1)
        ph = Phase.objects.create(entity=e, project=p, estimate_time=1)

        self.service.delete_phase(ph.entity.entity_id)
        ph.entity.refresh_from_db()
        self.assertTrue(ph.entity.is_deleted)