import uuid
from django.test import TestCase
from django.utils import timezone

from pms.services.basic.PmsUserService import PmsUserService
from pms.models import PmsUser

class PmsUserServiceTest(TestCase):
    
    def setUp(self):
        self.external_id = uuid.uuid4()
        self.user_service = PmsUserService()

    def test_read_or_create_user_existing_user(self):
        user = PmsUser.objects.create(
            external_id=self.external_id
        )

        result_user = self.user_service.read_or_create_user_by_external_id(self.external_id)

        if result_user == None:
            self.assertIsNotNone(result_user)
            return

        self.assertEqual(result_user.external_id, self.external_id)
        self.assertEqual(result_user, user)

    def test_read_or_create_user_new_user(self):
        new_external_id = uuid.uuid4()

        result_user = self.user_service.read_or_create_user_by_external_id(new_external_id)

        if result_user == None:
            self.assertIsNotNone(result_user)
            return

        self.assertEqual(result_user.external_id, new_external_id)

        user_in_db = PmsUser.objects.get(external_id=new_external_id)
        self.assertEqual(user_in_db, result_user)

    def test_update_user_display_name_success(self):
        original_external_id = self.external_id
        new_name = "john cena"
        self.user_service.read_or_create_user_by_external_id(original_external_id)

        updated_user = self.user_service.update_user_display_name(original_external_id, new_name)

        self.assertEqual(updated_user.display_name, new_name)
        
        db_user = PmsUser.objects.get(external_id=original_external_id)
        self.assertEqual(db_user.display_name, new_name)

    def test_delete_user_success(self):
        user = PmsUser.objects.create(external_id=self.external_id)

        deleted_user = self.user_service.delete_user(user.user_id)
        
        self.assertIsNotNone(deleted_user.deleted_at)
        self.assertEqual(deleted_user.external_id, self.external_id)

    def test_delete_user_already_deleted(self):
        user = PmsUser.objects.create(external_id=self.external_id)
        user.soft_delete()  # Mark as deleted
        user.save()

        user_service = PmsUserService()

        with self.assertRaises(Exception) as context:
            user_service.delete_user(user.user_id)

    def test_delete_user_not_found(self):
        non_existent_user_id = 999999

        with self.assertRaises(Exception) as context:
            self.user_service.delete_user(non_existent_user_id)

    # user activation/deactivation
    def test_deactivate_user_success(self):
        user = PmsUser.objects.create(external_id=self.external_id, is_active=True)

        deactivated_user = self.user_service.deactivate_user(user.user_id)

        self.assertFalse(deactivated_user.is_active)
        self.assertIsNone(deactivated_user.deleted_at)

    def test_deactivate_user_already_deactivated(self):
        user = PmsUser.objects.create(external_id=self.external_id, is_active=False)

        with self.assertRaises(Exception) as context:
            self.user_service.deactivate_user(user.user_id)

    def test_deactivate_user_not_found(self):
        non_existent_user_id = 999999

        with self.assertRaises(Exception) as context:
            self.user_service.deactivate_user(non_existent_user_id)
            

    def test_activate_user_success(self):
        user = PmsUser.objects.create(external_id=self.external_id, is_active=False)

        activated_user = self.user_service.activate_user(user.user_id)

        self.assertTrue(activated_user.is_active)
        self.assertIsNone(activated_user.deleted_at)

    def test_activate_user_already_active(self):
        user = PmsUser.objects.create(external_id=self.external_id, is_active=True)

        with self.assertRaises(Exception) as context:
            self.user_service.activate_user(user.user_id)

    def test_activate_user_is_deleted(self):
        user = PmsUser.objects.create(external_id=self.external_id, is_active=False, deleted_at=timezone.now())

        with self.assertRaises(Exception) as context:
            self.user_service.activate_user(user.user_id)

    def test_activate_user_not_found(self):
        non_existent_user_id = 999999

        with self.assertRaises(Exception) as context:
            self.user_service.activate_user(non_existent_user_id)