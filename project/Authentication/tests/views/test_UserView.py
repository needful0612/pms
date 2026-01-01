import json
from django.test import TestCase, Client
from django.urls import reverse

from Authentication.services.UserService import create_user
from Authentication.models import CustomUser
from Authentication.services.TokenHelperService import (
    decode_token
)

class AuthViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.login_url = reverse('auth.login')
        self.register_url = reverse('auth.register')
        self.logout_url = reverse('auth.logout')
        
        self.home_url = reverse('home')
        self.landing_url = reverse('landing')

        self.raw_password = "supersecretpassword"
        self.username = "eason"
        self.email = "eason@example.com"

        self.user = create_user(
            name="eason",
            email=self.email,
            username=self.username,
            raw_password=self.raw_password,
        )

    # --------------------------------------------------------------------------------
    # 1. REGISTER GET → renders template
    # --------------------------------------------------------------------------------
    def test_register_get_renders_template(self):
        resp = self.client.get(self.register_url)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'auth/register.html')

    # --------------------------------------------------------------------------------
    # 2. REGISTER POST success → redirect to login with next_url
    # --------------------------------------------------------------------------------
    def test_register_post_success(self):

        body = {
            "password_confirmation": self.raw_password,
            "password": self.raw_password,
            "username": "another_user111",
            "email": "another111@example.com",
            "name": "Another111",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=body
        )

        self.assertEqual(resp.status_code, 302)
        login_url = reverse("auth.login") + f"?next_url={self.home_url}"
        self.assertEqual(resp["Location"], login_url)

        user = CustomUser.objects.filter(username="another_user111").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.email, "another111@example.com") # type: ignore

    # --------------------------------------------------------------------------------
    # 3. REGISTER POST missing fields → return 200 page
    # --------------------------------------------------------------------------------
    def test_register_post_missing_fields(self):

        body = {
            "password_confirmation": self.raw_password,
            "password": "test",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=body
        )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "缺少必填資料")

    # --------------------------------------------------------------------------------
    # 3.1 REGISTER POST duplicate email → return error message
    # --------------------------------------------------------------------------------
    def test_register_post_duplicate_email(self):

        body_original={
                "password_confirmation": self.raw_password,
                "password": self.raw_password,
                "username": "unique_user1",
                "email": "duplicate@example.com",
                "name": "Unique User 1",
                "next_url": self.home_url
            }
        self.client.post(
            self.register_url,
            data=body_original
        )

        body = {
            "password_confirmation": self.raw_password,
            "password": self.raw_password,
            "username": "unique_user2",
            "email": "duplicate@example.com",
            "name": "Unique User 2",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=body
        )

        self.assertEqual(resp.status_code, 200)
        #self.assertContains(resp, "已有相同的 email")

    # --------------------------------------------------------------------------------
    # 3.2 REGISTER POST duplicate username → return error message
    # --------------------------------------------------------------------------------
    def test_register_post_duplicate_username(self):

        body_original={
                "password_confirmation": self.raw_password,
                "password": self.raw_password,
                "username": "duplicate_user",
                "email": "duplicate@example.com",
                "name": "Unique User 1",
                "next_url": self.home_url
            }
        self.client.post(
            self.register_url,
            data=body_original
        )

        body = {
            "password_confirmation": self.raw_password,
            "password": self.raw_password,
            "username": "duplicate_user",
            "email": "uniqueemail2@example.com",
            "name": "Unique User 2",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=body
        )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "已有相同的 username")

    # --------------------------------------------------------------------------------
    # 3.3 REGISTER POST duplicate name → return error message
    # --------------------------------------------------------------------------------
    def test_register_post_duplicate_name(self):

        self.client.post(
            self.register_url,
            data={
                "password_confirmation": self.raw_password,
                "password": self.raw_password,
                "username": "unique_user1",
                "email": "uniqueuser1@example.com",
                "name": "Duplicate Name",
                "next_url": self.home_url
            }
        )

        body = {
            "password_confirmation": self.raw_password,
            "password": self.raw_password,
            "username": "unique_user2",
            "email": "uniqueuser2@example.com",
            "name": "Duplicate Name",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=body
        )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "已有相同的 name")

    # --------------------------------------------------------------------------------
    # 3.5 REGISTER POST password confirmation mismatch → return error message
    # --------------------------------------------------------------------------------
    def test_register_post_password_confirmation_mismatch(self):

        body = {
            "password": self.raw_password,
            "password_confirmation": "mismatch_password",  # Different from raw password
            "username": "user_with_mismatch",
            "email": "mismatchpassword@example.com",
            "name": "Mismatch User",
            "next_url": self.home_url
        }

        resp = self.client.post(
            self.register_url,
            data=json.dumps(body),
            content_type='application/json'
        )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "確認密碼與密碼不同")

    # --------------------------------------------------------------------------------
    # 4. LOGIN GET with no tokens → render login page
    # --------------------------------------------------------------------------------
    def test_login_get_renders_template(self):

        resp = self.client.get(self.login_url)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "auth/login.html")

    # --------------------------------------------------------------------------------
    # 5. LOGIN GET with valid access token → auto login redirect
    # --------------------------------------------------------------------------------
    def test_login_get_with_access_token_auto_redirect(self):

        access_token = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": self.raw_password,
                "next_url": self.home_url
            }),
            content_type='application/json'
        ).cookies['access_token'].value

        resp = self.client.get(
            self.login_url,
            HTTP_COOKIE=f"access_token={access_token}"
        )

        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], self.home_url)
        self.assertIn("access_token", resp.cookies)

    # --------------------------------------------------------------------------------
    # 6. LOGIN POST success → returns access_token + refresh_token + redirect
    # --------------------------------------------------------------------------------
    def test_login_post_success(self):

        resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": self.raw_password,
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], self.home_url)

        access_token = resp.cookies['access_token'].value
        refresh_token = resp.cookies['refresh_token'].value

        self.assertIsNotNone(access_token)
        self.assertIsNotNone(refresh_token)

        payload = decode_token(access_token)
        self.assertEqual(payload["user_id"], str(self.user.user_id))

    # --------------------------------------------------------------------------------
    # 7. LOGIN POST missing password → render login with error
    # --------------------------------------------------------------------------------
    def test_login_post_missing_fields(self):

        resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "auth/login.html")
        self.assertContains(resp, "缺少必填項目")

    # --------------------------------------------------------------------------------
    # 8. LOGIN POST wrong password → render login page, no tokens
    # --------------------------------------------------------------------------------
    def test_login_post_wrong_password(self):

        resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": "wrongpass",
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "auth/login.html")
        self.assertContains(resp, "登入失敗")
        self.assertNotIn("access_token", resp.cookies)

    # --------------------------------------------------------------------------------
    # 9. LOGOUT POST success → deletes cookies + redirect
    # --------------------------------------------------------------------------------
    def test_logout_post_success(self):

        login_resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": self.raw_password,
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        access_token = login_resp.cookies["access_token"].value
        refresh_token = login_resp.cookies["refresh_token"].value

        resp = self.client.post(
            self.logout_url,
            data=json.dumps({"next_url": self.home_url}),
            content_type="application/json",
            HTTP_COOKIE=f"access_token={access_token}; refresh_token={refresh_token}"
        )

        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], self.home_url)

        self.assertEqual(resp.cookies["access_token"].value, "")
        self.assertEqual(resp.cookies["refresh_token"].value, "")
        self.assertEqual(resp.cookies["access_token"]["max-age"], 0)
        self.assertEqual(resp.cookies["refresh_token"]["max-age"], 0)

    # --------------------------------------------------------------------------------
    # 10. LOGOUT POST with no tokens → should still redirect (fallback behavior)
    # --------------------------------------------------------------------------------
    def test_logout_post_no_token(self):

        resp = self.client.post(
            self.logout_url,
            data=json.dumps({"next_url": self.home_url}),
            content_type="application/json"
        )

        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], self.home_url)