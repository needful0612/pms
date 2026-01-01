from django.test import TestCase
from django.utils import timezone
import datetime
from datetime import timedelta
import jwt
from django.conf import settings
from unittest.mock import patch

from Authentication.services.TokenManagementService import (
    issue_access_token, 
    issue_refresh_token, 
    get_existing_refresh_token,
    revoke_refresh_token,
    revoke_expired_refresh_tokens,
    cleanup_revoked_refresh_tokens,
    rotate_access_token,
)
from Authentication.models import CustomUser, RefreshToken
from Authentication.services.UserService import create_user

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

INACTIVE_THRESHOLD = 7
CLEANUP_THRESHHOLD = 1

class TestTokenManagementFunctions(TestCase):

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
        self.ip_1 = "127.0.0.1"
        self.agent_1 = "TestAgent/Chrome"
        self.ip_2 = "192.168.1.5"
        self.agent_2 = "TestAgent/Firefox"

    # 1. Success: Issue Access Token
    def test_issue_access_token_success(self):
        access_token = issue_access_token(self.user)
        
        self.assertIsNotNone(access_token)
        self.assertIsInstance(access_token, str)

        decoded_payload = jwt.decode(access_token, SECRET_KEY, algorithms=["HS256"])

        self.assertEqual(decoded_payload['user_id'], str(self.user.user_id))
        self.assertEqual(decoded_payload['type'], 'access') 
        
        expiration_time = datetime.datetime.fromtimestamp(decoded_payload['exp'])
        current_time = timezone.now().replace(tzinfo=None)  
        self.assertGreater(expiration_time, current_time)
        
        self.assertTrue(isinstance(decoded_payload['token_id'], str))

    # 2. Success: Issue Refresh Token (New Token)
    # verify the token returned from response are the same as the one in db
    def test_issue_refresh_token_success_session_1(self):
        refresh_token_response = issue_refresh_token(
            self.user, 
            ip=self.ip_1, 
            user_agent=self.agent_1
        )
        
        self.assertEqual(refresh_token_response["status"], "issued")
        token_id = refresh_token_response["token_id"]
        
        refresh_token = RefreshToken.objects.get(refresh_token_id=token_id)
        self.assertEqual(refresh_token.user, self.user)
        self.assertEqual(refresh_token.ip, self.ip_1)
        self.assertEqual(refresh_token.user_agent, self.agent_1)
        self.assertFalse(refresh_token.is_revoked)
        
        encoded_token = refresh_token_response["token"]
        token_id_from_response = refresh_token_response["token_id"]
    
        decoded_payload = jwt.decode(encoded_token, SECRET_KEY, algorithms=ALGORITHM)
        self.assertEqual(decoded_payload['user_id'], str(self.user.user_id))
        self.assertEqual(decoded_payload['token_id'], str(token_id_from_response))

        expiration_time = datetime.datetime.fromtimestamp(decoded_payload['exp'])
        current_time = timezone.now().replace(tzinfo=None)
        self.assertGreater(expiration_time, current_time)

    # 3. Failure: Issue Refresh Token (No Existing Valid Token)
    def test_issue_refresh_token_no_existing_valid_token(self):
        issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        
        response_2 = issue_refresh_token(self.user, ip=self.ip_2, user_agent=self.agent_2)
        self.assertEqual(response_2["status"], "issued")
        
        self.assertEqual(RefreshToken.objects.filter(user=self.user, is_revoked=False).count(), 2)

    # 4. Success: Refresh token rotation
    def test_refresh_token_rotation(self):
        initial_response = issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        initial_token_id = initial_response["token_id"]
        
        rotation_response = issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        rotation_token_id = rotation_response["token_id"]
        
        self.assertNotEqual(initial_token_id, rotation_token_id)
        
        self.assertTrue(RefreshToken.objects.get(refresh_token_id=initial_token_id).is_revoked)

    # 5. Success: Retrieve Existing Refresh Token (Valid Token)
    def test_get_existing_refresh_token_success(self):
        issue_refresh_token(self.user, self.ip_1, self.agent_1)
        token_id_2 = issue_refresh_token(self.user, self.ip_2, self.agent_2)['token_id']
        
        existing_token = get_existing_refresh_token(
            self.user, 
            ip=self.ip_2, 
            user_agent=self.agent_2
        )
        
        self.assertIsNotNone(existing_token)
        self.assertEqual(existing_token.refresh_token_id, token_id_2)

    # 6. Failure: Retrieve Existing Refresh Token (No Valid Token)
    def test_get_existing_refresh_token_no_valid_token(self):
        issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        
        existing_token = get_existing_refresh_token(
            self.user, 
            ip=self.ip_2, 
            user_agent=self.agent_2
        )
        self.assertIsNone(existing_token)

    # 7. Failure: Retrieve Expired Refresh Token
    def test_get_existing_refresh_token_expired_token(self):
        response = issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        token_id = response["token_id"]
        
        refresh_token = RefreshToken.objects.get(refresh_token_id=token_id)
        refresh_token.expired_at = timezone.now() - datetime.timedelta(days=1)
        refresh_token.save()

        expired_token = get_existing_refresh_token(
            self.user, 
            ip=self.ip_1, 
            user_agent=self.agent_1
        )
        self.assertIsNone(expired_token)

    # 8. Failure: Retrieve Revoked Refresh Token
    def test_get_existing_refresh_token_revoked_token(self):
        response = issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        token_id = response["token_id"]
        
        refresh_token = RefreshToken.objects.get(refresh_token_id=token_id)
        refresh_token.is_revoked = True
        refresh_token.save()

        revoked_token = get_existing_refresh_token(
            self.user, 
            ip=self.ip_1, 
            user_agent=self.agent_1
        )
        self.assertIsNone(revoked_token)

    # 9. Success: Revoke Refresh Token
    def test_revoke_refresh_token_success(self):
        response_1 = issue_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        response_2 = issue_refresh_token(self.user, ip=self.ip_2, user_agent=self.agent_2)
        
        revoke_response = revoke_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)
        self.assertEqual(revoke_response["status"], "success")
        
        self.assertTrue(RefreshToken.objects.get(refresh_token_id=response_1["token_id"]).is_revoked)
        self.assertFalse(RefreshToken.objects.get(refresh_token_id=response_2["token_id"]).is_revoked)

    # 10. Failure: Revoke Refresh Token (No Valid Token)
    def test_revoke_refresh_token_no_valid_token(self):
        revoke_response = revoke_refresh_token(self.user, ip=self.ip_1, user_agent=self.agent_1)

        self.assertEqual(revoke_response["status"], "failed")
        self.assertEqual(revoke_response["detail"], "token not existed.")
    
    #-------------------------
    # 1. Success: Rotate Access Token (with valid refresh token)
    def test_rotate_access_token_success(self):
        issue_refresh_token_response = issue_refresh_token(self.user, self.ip_1, self.agent_1)
        self.assertEqual(issue_refresh_token_response["status"], "issued")

        rotate_response = rotate_access_token(self.user, self.ip_1, self.agent_1)

        self.assertEqual(rotate_response["status"], "success")

        rotated_access_token = rotate_response.get("access_token")
        new_refresh_token = rotate_response.get("refresh_token")

        self.assertIsNotNone(rotated_access_token)
        self.assertIsNotNone(new_refresh_token)

        self.assertIsInstance(rotated_access_token, str)
        self.assertIsInstance(new_refresh_token, str)

        decoded_payload = jwt.decode(rotated_access_token, SECRET_KEY, algorithms=ALGORITHM)
        self.assertEqual(decoded_payload['user_id'], str(self.user.user_id))
        self.assertEqual(decoded_payload['type'], 'access')

        decoded_refresh_payload = jwt.decode(new_refresh_token, SECRET_KEY, algorithms=ALGORITHM)
        self.assertEqual(decoded_refresh_payload['user_id'], str(self.user.user_id))
        self.assertEqual(decoded_refresh_payload['type'], 'refresh')

    # 2. Failed: Rotate Access Token (with no refresh token)
    def test_rotate_access_token_no_valid_token(self):
        response = rotate_access_token(self.user, self.ip_1, self.agent_1)
    
        self.assertEqual(response["status"], "error")
        self.assertEqual(response["detail"], "No existing refresh token found")

    # 3. Failure: Rotate Access Token (with expired or revoked refresh token)
    def test_rotate_access_token_expired_or_revoked_token(self):
        refresh_token_response = issue_refresh_token(self.user, self.ip_1, self.agent_1)
        refresh_token_id = refresh_token_response["token_id"]
        refresh_token = RefreshToken.objects.get(refresh_token_id=refresh_token_id)
        
        refresh_token.expired_at = timezone.now() - datetime.timedelta(days=1)
        refresh_token.save()

        response = rotate_access_token(self.user, self.ip_1, self.agent_1)
        
        self.assertEqual(response["status"], "error")
        self.assertEqual(response["detail"], "No existing refresh token found")

        refresh_token.is_revoked = True
        refresh_token.save()

        response = rotate_access_token(self.user, self.ip_1, self.agent_1)
        
        self.assertEqual(response["status"], "error")
        self.assertEqual(response["detail"], "No existing refresh token found")
        
    #-------------------------
    # 1. success revoke refresh_tokens
    def test_revoke_expired_refresh_token_success(self):
        # expired token
        expired_token = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            expired_at=timezone.now() - timedelta(days=1),
            created_at=timezone.now() - timedelta(days=5),
            last_used_at=timezone.now() - timedelta(days=2),
        )

        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = revoke_expired_refresh_tokens(self.user, self.ip_1)

        expired_token.refresh_from_db()
        self.assertTrue(expired_token.is_revoked)
        self.assertEqual(expired_token.reason, "expired")
        self.assertIsNotNone(expired_token.revoked_at)

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 1)

        mock_write_log.assert_called_with(
            user=self.user,
            category="auth_token",
            ip=self.ip_1,
            action="revoke_expired_token",
            status="success",
            details="total 1 tokens revoked"
        )

    # 2. no expired_token
    def test_revoke_expired_refresh_token_no_expired_token(self):
        
        non_expired_token = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            expired_at=timezone.now() + datetime.timedelta(days=1),
            created_at=timezone.now(),
            last_used_at=timezone.now(),
        )
        
        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = revoke_expired_refresh_tokens(self.user, self.ip_1)
        
        non_expired_token.refresh_from_db()
        self.assertFalse(non_expired_token.is_revoked)
        
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 0)
        
        mock_write_log.assert_called_with(
            user=self.user,
            category="auth_token",
            ip=self.ip_1,
            action="revoke_expired_token",
            status="success",
            details="total 0 tokens revoked"
        )
    
    # 3. Token is not expired AND last used recently (< INACTIVE_THRESHOLD days)
    def test_revoke_expired_refresh_token_no_expired_token(self):
        non_expired_token = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            expired_at=timezone.now() + timedelta(days=1),
            created_at=timezone.now(),
            last_used_at=timezone.now(),
        )

        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = revoke_expired_refresh_tokens(self.user, self.ip_1)

        non_expired_token.refresh_from_db()
        self.assertFalse(non_expired_token.is_revoked)

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 0)

        mock_write_log.assert_called_with(
            user=self.user,
            category="auth_token",
            ip=self.ip_1,
            action="revoke_expired_token",
            status="success",
            details="total 0 tokens revoked"
        )

    # 4. Token not expired but last_used_at older than threshold → should be revoked
    def test_revoke_refresh_token_inactive(self):
        old_token = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            expired_at=timezone.now() + timedelta(days=5),
            created_at=timezone.now() - timedelta(days=10),
            last_used_at=timezone.now() - timedelta(days=INACTIVE_THRESHOLD + 1),
        )

        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = revoke_expired_refresh_tokens(self.user, self.ip_1)

        old_token.refresh_from_db()
        self.assertTrue(old_token.is_revoked)
        self.assertEqual(old_token.reason, "expired")
        self.assertIsNotNone(old_token.revoked_at)

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 1)

    #--------------------
    def test_cleanup_revoked_refresh_token_success(self):

        cutoff = timezone.now() - datetime.timedelta(days=CLEANUP_THRESHHOLD)

        revoked_token_1 = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            is_revoked=True,
            expired_at=cutoff - datetime.timedelta(days=1),
            revoked_at=cutoff - datetime.timedelta(days=1),
            last_used_at=cutoff - datetime.timedelta(days=1),
            created_at=timezone.now(),
        )

        revoked_token_2 = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            is_revoked=True,
            expired_at=cutoff - datetime.timedelta(days=2),
            revoked_at=cutoff - datetime.timedelta(days=2),
            last_used_at=cutoff - datetime.timedelta(days=2),
            created_at=timezone.now(),
        )

        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = cleanup_revoked_refresh_tokens(self.user, self.ip_1)

        self.assertEqual(
            RefreshToken.objects.filter(refresh_token_id=revoked_token_1.refresh_token_id).count(),
            0
        )
        self.assertEqual(
            RefreshToken.objects.filter(refresh_token_id=revoked_token_2.refresh_token_id).count(),
            0
        )

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 2)

        mock_write_log.assert_called_with(
            user=self.user,
            category="auth_token",
            ip=self.ip_1,
            action="deleted_revoked_token",
            status="success",
            details="total 2 tokens deleted"
        )

    def test_cleanup_revoked_refresh_token_no_revoked_tokens(self):

        recent_revoked_token = RefreshToken.objects.create(
            user=self.user,
            ip=self.ip_1,
            user_agent=self.agent_1,
            is_revoked=True,
            expired_at=timezone.now() + datetime.timedelta(days=1),
            revoked_at=timezone.now(),
            last_used_at=timezone.now(),
            created_at=timezone.now(),
        )

        with patch('Authentication.services.TokenManagementService.write_log') as mock_write_log:
            response = cleanup_revoked_refresh_tokens(self.user, self.ip_1)

        self.assertEqual(
            RefreshToken.objects.filter(refresh_token_id=recent_revoked_token.refresh_token_id).count(),
            1
        )

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["token_count"], 0)

        mock_write_log.assert_called_with(
            user=self.user,
            category="auth_token",
            ip=self.ip_1,
            action="deleted_revoked_token",
            status="success",
            details="total 0 tokens deleted"
        )

