import uuid
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from pms.services.PmsUserService import PmsUserService
from pms.models import PmsUser


class PmsUserServiceTest(TestCase):
    
    def setUp(self):
        self.external_id = uuid.uuid4()

    def test_get_or_create_user_existing_user(self):
        user = PmsUser.objects.create(external_id=self.external_id)
        
        user_service = PmsUserService(external_id=self.external_id)

        result_user = user_service.get_or_create_user()

        self.assertEqual(result_user.external_id, self.external_id)
        self.assertEqual(result_user, user)

    def test_get_or_create_user_new_user(self):
        new_external_id = uuid.uuid4()
        user_service = PmsUserService(external_id=new_external_id)

        result_user = user_service.get_or_create_user()

        self.assertEqual(result_user.external_id, new_external_id)

        user_in_db = PmsUser.objects.get(external_id=new_external_id)
        self.assertEqual(user_in_db, result_user)

    def test_delete_user_success(self):
        user = PmsUser.objects.create(external_id=self.external_id)
        
        user_service = PmsUserService(external_id=self.external_id)

        deleted_user = user_service.delete_user()
        
        self.assertIsNotNone(deleted_user.deleted_at)
        self.assertEqual(deleted_user.external_id, self.external_id)

    def test_delete_user_already_deleted(self):
        user = PmsUser.objects.create(external_id=self.external_id)
        user.soft_delete()  # Mark as deleted
        user.save()

        user_service = PmsUserService(external_id=self.external_id)

        with self.assertRaises(Exception) as context:
            user_service.delete_user()

        self.assertEqual(str(context.exception), "Error: User is already soft-deleted.")

    def test_delete_user_not_found(self):
        non_existent_external_id = uuid.uuid4()
        user_service = PmsUserService(external_id=non_existent_external_id)

        with self.assertRaises(ObjectDoesNotExist) as context:
            user_service.delete_user()

        self.assertEqual(str(context.exception), f"User with external_id {non_existent_external_id} does not exist.")

    # user activation/deactivation
    def test_deactivate_user_success(self):
        """Tests successful suspension of an active user."""
        PmsUser.objects.create(external_id=self.external_id, is_active=True)
        user_service = PmsUserService(external_id=self.external_id)

        deactivated_user = user_service.deactivate_user()

        self.assertFalse(deactivated_user.is_active)
        self.assertIsNone(deactivated_user.deleted_at)

    def test_deactivate_user_already_deactivated(self):
        """Tests error when trying to deactivate an already suspended user."""
        PmsUser.objects.create(external_id=self.external_id, is_active=False)
        user_service = PmsUserService(external_id=self.external_id)

        with self.assertRaises(Exception) as context:
            user_service.deactivate_user()
            
        self.assertEqual(str(context.exception), "Error: User is already deactivated.")

    def test_deactivate_user_not_found(self):
        """Tests error when deactivating a non-existent user."""
        non_existent_external_id = uuid.uuid4()
        user_service = PmsUserService(external_id=non_existent_external_id)

        with self.assertRaises(ObjectDoesNotExist):
            user_service.deactivate_user()
            

    def test_activate_user_success(self):
        """Tests successful restoration of a suspended user."""
        PmsUser.objects.create(external_id=self.external_id, is_active=False)
        user_service = PmsUserService(external_id=self.external_id)

        activated_user = user_service.activate_user()

        self.assertTrue(activated_user.is_active)
        self.assertIsNone(activated_user.deleted_at)

    def test_activate_user_already_active(self):
        """Tests error when trying to activate an already active user."""
        PmsUser.objects.create(external_id=self.external_id, is_active=True)
        user_service = PmsUserService(external_id=self.external_id)

        with self.assertRaises(Exception) as context:
            user_service.activate_user()
            
        self.assertEqual(str(context.exception), "Error: User is already active.")

    def test_activate_user_is_deleted(self):
        """Tests error when trying to activate an archived/soft-deleted user."""
        user = PmsUser.objects.create(external_id=self.external_id, is_active=False, deleted_at=timezone.now())
        user_service = PmsUserService(external_id=self.external_id)

        with self.assertRaises(Exception) as context:
            user_service.activate_user()
            
        self.assertEqual(str(context.exception), "Error: Cannot activate an archived user. Restore them first by clearing `deleted_at`.")

    def test_activate_user_not_found(self):
        """Tests error when activating a non-existent user."""
        non_existent_external_id = uuid.uuid4()
        user_service = PmsUserService(external_id=non_existent_external_id)

        with self.assertRaises(ObjectDoesNotExist):
            user_service.activate_user()