import json
import jwt
import time
import datetime
from django.urls import reverse
from django.conf import settings
from django.utils import timezone

from Authentication.services.TokenManagementService import (
    revoke_refresh_token,
    rotate_access_token,
    get_existing_refresh_token
)

from Authentication.services.TokenHelperService import (
    decode_token
)

from Authentication.services.UserService import (
    get_user_by_user_id,
)

# utils main goal is interact with request

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

def get_post_request_data(request):
    data = {}
    try:
        data = json.loads(request.body.decode('utf-8'))
        if not isinstance(data, dict):
            data = {} 
                    
    except json.JSONDecodeError:
        if request.POST:
            data = request.POST
        else:
            data = {}
    
    return data


def get_access_token_from_request(request):
    return request.COOKIES.get('access_token')

def get_refresh_token_from_request(request):
    return request.COOKIES.get('refresh_token')

#-------access token utils(main)
def validate_access_token(request):
    token = get_access_token_from_request(request)

    if not token:
        return None, "no token"

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        user = get_user_by_user_id(payload['user_id'])
        if not user:
            return None, "no user"

        return user, None

    except jwt.ExpiredSignatureError:
        return user, "expired"

    except jwt.InvalidTokenError:
        return None, "invalid"

    except Exception:
        return None, "invalid"
    
def get_or_rotate_access_token(request):
    try:
        access_token = get_access_token_from_request(request)
        if access_token:
            return {"status": "success", "access_token": access_token}
        
        refresh_token_payload = retrieve_refresh_token_content(request)
        if refresh_token_payload:
            user = get_user_by_user_id(refresh_token_payload.get('user_id'))
            rotation_response = rotate_access_token(user, get_client_ip(request), get_user_agent(request))
            
            if rotation_response.get("status") == "error":
                return rotation_response
            
            return {
                "status": "success",
                "access_token": rotation_response['access_token'],
                "refresh_token": rotation_response['refresh_token'] 
            }
        
        return {"status": "error", "detail": "No refresh token found"}
    
    except Exception as e:
        return {"status": "error", "detail": str(e)}
        
def retrieve_access_token_content(request):
    access_token = get_access_token_from_request(request)
    
    if not access_token:
        return None
    
    try:
        payload = decode_token(access_token)

        return payload
    
    except jwt.InvalidTokenError:
        raise Exception("Invalid token.")

#-------refresh token utils(unit)
"""
local storage alternative,not used now

def get_tokens_from_header(request):
    access_token = request.headers.get('Authorization')
    refresh_token = request.headers.get('X-Refresh-Token')

    return access_token, refresh_token


def get_tokens_from_cookie(request):
    access_token = request.COOKIES.get('access_token')
    refresh_token = request.COOKIES.get('refresh_token')

    return access_token, refresh_token
"""

"""
檢查refresh_token會順便對比db內的refresh_token
如果超時 or 被revoke 則不會有refresh_token被撈出 => 這邊會 return None
"""
def validate_refresh_token(request):
    token = get_refresh_token_from_request(request)
    ip = get_client_ip(request)
    user_agent = get_user_agent(request)

    if not token:
        return None, "no token"

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        user = get_user_by_user_id(payload['user_id'])
        if not user:
            return None, "no user"
        
        try:
            existing_refresh_token = get_existing_refresh_token(user, ip, user_agent)
            if existing_refresh_token:
                return user, None
            else:
                return None, "invalid"
            
        except Exception:
            return None, "invalid"

    except jwt.ExpiredSignatureError:
        return user, "expired"

    except jwt.InvalidTokenError:
        return None, "invalid"

    except Exception:
        return None, "invalid"
    
def retrieve_refresh_token_content(request):
    refresh_token = get_refresh_token_from_request(request)
    
    if not refresh_token:
        return None
    
    try:
        payload = decode_token(refresh_token)

        return payload
    
    except jwt.InvalidTokenError:
        raise Exception("Invalid token.")

def revoke_refresh_token_for_user(user, request, reason="revoked"):
    ip = get_client_ip(request)
    user_agent = get_user_agent(request)
    return revoke_refresh_token(user,ip, user_agent, reason)

#-----others utils
def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
        
    return ip

def get_user_agent(request):
    user_agent = request.META.get('HTTP_USER_AGENT', 'unknown') 
    return user_agent