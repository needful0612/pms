
import jwt
from django.utils import timezone
from django.shortcuts import redirect
from django.shortcuts import render
from django.http import JsonResponse, HttpResponseRedirect

class AccessTokenValidationMiddleware:
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.LOGIN_URL = None
        self.REGISTER_URL = None
        self.LANDING_URL = None
        
    def is_protected_path(self, current_path):
        PROTECTED_PREFIXES = [
            "/home",
            "/pms/",
        ]
        """Checks if the path requires authentication."""
        for prefix in PROTECTED_PREFIXES:
            if current_path.startswith(prefix):
                return True
        return False
    
    def redirect_to_login(self, request):
        """Helper to create the redirect response."""
        next_url = request.get_full_path()
        login_url = self.LOGIN_URL
        redirect_target = f"{login_url}?next_url={next_url}"

        response = redirect(redirect_target)
        response.delete_cookie('access_token', path='/')
        return response

    def __call__(self, request):
        from django.urls import reverse
        from Authentication.services.TokenHelperService import (
            get_cookie_max_age
        )
        
        from Authentication.utils.tokenUtils import (
            rotate_access_token,
            get_client_ip,
            get_user_agent,
            validate_access_token,
            validate_refresh_token,
            get_or_rotate_access_token
        )

        from AuditLogs.services import write_log
        
        self.LOGIN_URL = reverse('auth.login')
        self.REGISTER_URL = reverse('auth.register')
        self.LANDING_URL = reverse('landing')
        
        if not self.is_protected_path(request.path):
            return self.get_response(request)

        #----
        user, error = validate_access_token(request)
        #----
        rotated_access_token = None
        
        if error == "invalid":
            write_log(
                user=user,
                ip=get_client_ip(request),
                category="auth",
                action="user_access",
                status="failed",
                details="invalid or inactive credentials(access_token)"
            )
            return self.redirect_to_login(request)
        
        if not user:
            # 無access_token
            user, error = validate_refresh_token(request)

            # refresh_token有問題
            if error == "invalid":
                write_log(
                    user=user,
                    ip=get_client_ip(request),
                    category="auth",
                    action="user_access",
                    status="failed",
                    details="invalid or inactive credentials(refresh_Token)"
                )
                return self.redirect_to_login(request)
            # refresh_token也撈不出user=>invalid token
            if not user:
                return self.redirect_to_login(request)
            
            rotation_response = get_or_rotate_access_token(request)
            if rotation_response["status"] != "success":
                return self.redirect_to_login(request)

            rotated_access_token = rotation_response["access_token"]
        
        request.user = user
        response = self.get_response(request)
        
        if rotated_access_token:
            response.set_cookie(
                "access_token",
                rotation_response["access_token"],
                max_age=get_cookie_max_age(rotation_response["access_token"]),
                httponly=True,
                secure=True,
                samesite='Lax'
            )
            
        return response