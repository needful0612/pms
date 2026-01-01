import json
import uuid
import jwt
from django.test import TestCase, RequestFactory
from django.urls import reverse
from unittest.mock import patch
from django.http import HttpResponse
from django.conf import settings

from Authentication.middleware.AccessTokenValidationMiddleware import AccessTokenValidationMiddleware
from Authentication.models import CustomUser, RefreshToken
from Authentication.services.UserService import create_user

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

class test_AccessTokenValidationMiddleware(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = AccessTokenValidationMiddleware(get_response=lambda r: HttpResponse("response"))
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
        
        self.home_url = reverse('home')
        self.login_url = reverse('auth.login')

    # 1. Success: unprotected route goes through without validation
    def test_unprotected_path_pass_through(self):
        login_url = reverse('auth.login')
        request = self.factory.get(login_url)
        response = self.middleware(request)
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "response")

    # 2. Failure: No token, should redirect to login
    @patch('Authentication.utils.tokenUtils.retrieve_access_token_content')
    def test_no_token_redirects_to_login(self, mock_retrieve):
        mock_retrieve.return_value = None
        request = self.factory.get('/pms/home')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('auth.login'), response.url)
        
    # 3 Failure: Expired token, revoked refresh token   
    def test_expired_token_with_revoked_refresh_token(
        self
    ):   
        resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": self.raw_password,
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        access_token = resp.cookies['access_token'].value
        refresh_token = resp.cookies['refresh_token'].value
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        refresh_token_id = payload.get('token_id')

        refresh_token_obj = RefreshToken.objects.get(refresh_token_id=refresh_token_id)
        refresh_token_obj.is_revoked = True
        refresh_token_obj.save()

        expired_max_age = -3600
        response_with_expired_token = resp
        response_with_expired_token.set_cookie(
            'access_token', 
            value=access_token,
            max_age=expired_max_age,
            httponly=True,
            secure=True,
            samesite='Lax'
        )

        request = self.factory.get('/pms/home')
        response = self.middleware(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn('Location', response.headers)
        self.assertTrue(response.headers['Location'].startswith(self.login_url))
    
    # 3.1 Failure: Expired token, but refresh token is valid, rotation should happen
    def test_expired_token_with_successful_rotation(
        self
    ):

        resp = self.client.post(
            self.login_url,
            data=json.dumps({
                "identifier": self.username,
                "password": self.raw_password,
                "next_url": self.home_url
            }),
            content_type='application/json'
        )

        access_token =  resp.cookies['access_token'].value
        expired_max_age = -3600 

        response_with_expired_token = resp
        response_with_expired_token.set_cookie(
            'access_token', 
            value=access_token,
            max_age=expired_max_age,
            httponly=True,
            secure=True,
            samesite='Lax'
        )
        
        request = self.factory.get('/pms/home')
    
        response = self.middleware(request)

        new_access_token = response.cookies['access_token'].value
        
        self.assertNotEqual(new_access_token, access_token)
        self.assertEqual(response.status_code, 302)
        
    # 4. Failure: Expired token, but rotation fails, should redirect to login
    @patch('Authentication.utils.tokenUtils.retrieve_access_token_content')
    @patch('Authentication.utils.tokenUtils.rotate_access_token')
    @patch('Authentication.services.UserService.get_user_by_user_id')
    def test_expired_token_with_failed_rotation(self, mock_get_user, mock_rotate, mock_retrieve):
        mock_retrieve.return_value = {'user_id': self.user.user_id}
        mock_rotate.return_value = None
        mock_get_user.return_value = self.user

        request = self.factory.get('/pms/home')
        response = self.middleware(request)
        
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('auth.login'), response.url) 

    # 5. Success: Valid token and active user allows request
    @patch('Authentication.utils.tokenUtils.validate_access_token')
    def test_valid_token_allows_request(self, mock_validate):
        mock_validate.return_value = (self.user, None)

        request = self.factory.get('/pms/home')

        response = self.middleware(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "response")
        
        self.assertEqual(request.user, self.user)
        mock_validate.assert_called_once_with(request)
        
    # 6. Failure: Valid token but inactive user redirects to login
    @patch('Authentication.utils.tokenUtils.validate_access_token')
    def test_inactive_user_redirects_to_login(self, mock_validate):
        mock_validate.return_value = (self.user, "invalid")

        request = self.factory.get('/pms/home')

        response = self.middleware(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('auth.login'), response.url)

    # 7. Failure: Token present but user not found, redirects to login
    @patch('Authentication.utils.tokenUtils.retrieve_access_token_content')
    @patch('Authentication.services.UserService.get_user_by_user_id')
    def test_token_present_but_user_not_found_redirects(self, mock_get_user, mock_retrieve):
        mock_retrieve.return_value = {'user_id': self.user.user_id}
        mock_get_user.return_value = None

        request = self.factory.get('/pms/home')

        response = self.middleware(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('auth.login'), response.url)
