from django.test import TestCase
from django.utils import timezone
import datetime

from Authentication.services.UserService import create_user, authenticate_user
from Authentication.models import CustomUser 

class test_UserFunctions(TestCase):

    def setUp(self):
        self.raw_password = "supersecretpasswordomgyouarenotgonnaguessit"
        self.username = "eason"
        self.email = "eason@example.com"
        self.user = create_user(
            name="eason",
            email=self.email,
            username=self.username,
            raw_password=self.raw_password,
        )

    # 1. Success: Successful User Creation (Check the actual password)
    def test_successful_user_creation(self):
        initial_count = CustomUser.objects.count()
        test_password = "badpassword"
        new_user = create_user(
            name="New User", 
            email="new@example.com", 
            username="newuser", 
            raw_password=test_password
        )
        self.assertEqual(CustomUser.objects.count(), initial_count + 1)
        self.assertTrue(new_user.check_password(test_password))

    # 2. Success: Staff User Creation
    def test_successful_staff_user_creation(self):
        new_staff_user = create_user(
            name="Admin User",
            email="admin@example.com",
            username="adminuser",
            raw_password="adminpass",
            is_staff=True
        )
        self.assertTrue(new_staff_user.is_staff)
        self.assertTrue(new_staff_user.check_password("adminpass"))

    # 3. Failure: Duplicate Username
    def test_duplicate_username_raises_error(self):
        with self.assertRaisesMessage(ValueError, f"The username '{self.username}' is already taken."):
            create_user(
                name="Fail User",
                email="fail@example.com",
                username=self.username,
                raw_password="test"
            )

    # 4. Failure: Duplicate Email
    def test_duplicate_email_raises_error(self):
        with self.assertRaisesMessage(ValueError, f"The email '{self.email}' is already in use."):
            create_user(
                name="Fail User",
                email=self.email,
                username="fail_user",
                raw_password="test"
            )

    # 5. Success: Authentication by Username
    def test_authenticate_by_username_success(self):
        old_last_active = self.user.last_active
        
        authenticated_user = authenticate_user(self.username, self.raw_password)
        
        self.assertEqual(authenticated_user, self.user)
        
        updated_user = CustomUser.objects.get(username=self.username)
        self.assertIsNotNone(updated_user.last_active) 
        self.assertIsInstance(updated_user.last_active, datetime.datetime)

    # 6. Success: Authentication by Email
    def test_authenticate_by_email_success(self):
        authenticated_user = authenticate_user(self.email, self.raw_password)
        
        self.assertEqual(authenticated_user, self.user)

    # 7. Failure: Wrong Password
    def test_authenticate_wrong_password_fails(self):
        user = authenticate_user(self.username, "definitelynotthepassword")
        self.assertIsNone(user)

    # 8. Failure: Non-Existent User
    def test_authenticate_non_existent_user_fails(self):
        user = authenticate_user("nonexistentuser", "anypassword")
        self.assertIsNone(user)