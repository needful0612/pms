import uuid
import jwt
import datetime
from django.db import transaction
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
# prevent circular import, might as well keep this service clean from import other service and utils
from Authentication.models import CustomUser
from Authentication.models import RefreshToken

from AuditLogs.services import write_log

ACCESS_TOKEN_TIMEOUT = 60
DEFAULT_REFRESH_TOKEN_TIMEOUT = timedelta(days=3) 

BATCH_SIZE = 100
#value to control how long to revoke inactive refresh token
INACTIVE_THRESHOLD = 7
CLEANUP_THRESHHOLD = 1

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

#--------access token-------------
def get_access_token_payload(user_id):
    token_id = uuid.uuid4()
    exp = timezone.now() + timedelta(minutes=ACCESS_TOKEN_TIMEOUT)
    
    payload = {
        "user_id": str(user_id),
        "exp": int(exp.timestamp()),
        "iat": int(timezone.now().timestamp()),
        "type": "access",
        "token_id": str(token_id)
    }

    return payload

def issue_access_token(user):
    if not user:
        return None
    payload = get_access_token_payload(user.user_id)
    encoded_token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_token

#---------refresh token------------
"""
token_id,frontend/backend統一
custom_timeout_int_days 可傳入參數指定refresh_token的有效期限(日)
目前remember me可能會用到

parameter: token_id, user_id, custom_timeout_int_days(default=0)
return: payload
"""
def get_refresh_token_payload(token_id, user_id, custom_timeout_int_days):
    if custom_timeout_int_days == 0:
        exp = timezone.now() + DEFAULT_REFRESH_TOKEN_TIMEOUT
    else:
        exp = timezone.now() + timedelta(days=custom_timeout_int_days)
    
    payload = {
        "user_id": str(user_id),
        "exp": int(exp.timestamp()),
        "iat": int(timezone.now().timestamp()),
        "type": "refresh",
        "token_id": str(token_id)
    }

    return payload

def issue_refresh_token(user, ip, user_agent, duration_in_days=0):
    try:
        existing_token = get_existing_refresh_token(user, ip, user_agent)
        
        if existing_token:
            existing_token.is_revoked = True
            existing_token.reason = "reissued token"
            existing_token.revoked_at = timezone.now()
            existing_token.save()

        status = "issued"
        message = f"Refresh token issued for user id: {user.user_id}"
        token_id = uuid.uuid4()
        payload = get_refresh_token_payload(token_id, user.user_id, duration_in_days)

        created_at = timezone.make_aware(datetime.datetime.fromtimestamp(payload['iat']))
        expired_at = timezone.make_aware(datetime.datetime.fromtimestamp(payload['exp']))

        refresh_token_in_db = RefreshToken(
            refresh_token_id=token_id,
            user=user,
            ip=ip,
            user_agent=user_agent,
            created_at=created_at,
            last_used_at=timezone.now(),
            expired_at=expired_at,
        )
        refresh_token_in_db.save()

        encoded_refresh_token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

        return {
            "status": status,
            "message": message,
            "token_id": refresh_token_in_db.refresh_token_id,
            "token": encoded_refresh_token,
        }

    except Exception as e:
        return {"status": "error", "detail": str(e)}
    
def get_existing_refresh_token(user, ip, user_agent):
    if not user or not ip or not user_agent:
        return None
    
    try:
        existing_token = RefreshToken.objects.filter(
            user=user,
            ip=ip,
            user_agent=user_agent,
            is_revoked=False,
            expired_at__gt=timezone.now()
        ).first()
        
        if existing_token:
            return existing_token
        else:
            return None
    
    except Exception as e:
        return {"status": "error", "detail": str(e)}
    
def revoke_refresh_token(user, ip, user_agent, reason = "revoked"):
    try:
        existing_token = get_existing_refresh_token(user, ip, user_agent)
        
        if existing_token:
            existing_token.is_revoked = True
            existing_token.reason = reason
            existing_token.revoked_at = timezone.now()
            existing_token.save()
        
            return {
                "status": "success", 
                "token_id": existing_token.refresh_token_id
                }
        else:
            return {
                "status": "failed", 
                "detail": "token not existed."
                }
    
    except Exception as e:
        return {"status": "error", "detail": str(e)}
#---------actions involve both access and refesh_token------------
"""
先檢查有沒有refresh_token
進來這個function應該要有
"""
def rotate_access_token(user, ip, user_agent, duration_in_days=0):
    try:
        refresh_token = get_existing_refresh_token(user, ip, user_agent)
        
        if not refresh_token:
            return {"status": "error", "detail": "No existing refresh token found"}
        
        revoke_response = revoke_refresh_token(user, ip, user_agent, reason="reissued token")
        if revoke_response["status"] != "success":
            return revoke_response
        
        new_refresh_token_response = issue_refresh_token(user, ip, user_agent, duration_in_days)
        if new_refresh_token_response["status"] != "issued":
            return {"status": "error", "detail": "Failed to issue new refresh token"}
        
        new_access_token = issue_access_token(user)
        if not new_access_token:
            return {"status": "error", "detail": "Failed to issue new access token"}
        
        return {
            "status": "success",
            "access_token": new_access_token,
            "refresh_token": new_refresh_token_response["token"]
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

#---------bulk process refresh token------------
"""
系統性大量無效化過期的token
統一在這邊寫入log
"""
def revoke_expired_refresh_tokens(user = None, ip = "127.0.0.1", reason = "expired"):
    now = timezone.now()
    try:
        tokens_to_revoke = RefreshToken.objects.filter(
            Q(expired_at__lte=now) |
            Q(is_revoked=True) |
            Q(last_used_at__lt=now - timedelta(days=INACTIVE_THRESHOLD))
        )
        token_count = tokens_to_revoke.count()
        
        # might need to batch process this part later
        tokens_to_revoke.update(
            is_revoked=True,
            reason=reason,
            revoked_at=now
        )
        
        write_log(
			user=user,
			category="auth_token",
            ip=ip,
			action="revoke_expired_token",
			status="success",
			details=f'total {token_count} tokens revoked'
		)
        
        return {
            "status": "success", 
            "token_count": token_count
            }
    
    except Exception as e:
        write_log(
			user=user,
			category="auth_token",
            ip=ip,
			action="revoke_expired_token",
			status="failed",
			details=str(e)
		)
        return {"status": "error", "message": str(e)}
"""
系統性大量清理無效且過期一天的token
統一在這邊寫入log
"""
def cleanup_revoked_refresh_tokens(user = None, ip = "127.0.0.1", reason = "expired"):
    cutoff = timezone.now() - datetime.timedelta(days=CLEANUP_THRESHHOLD)
    try:
        tokens_to_delete = RefreshToken.objects.filter(
            is_revoked=True
        ).filter(
            Q(expired_at__lt=cutoff) |
            Q(last_used_at__lt=cutoff) |
            Q(revoked_at__lt=cutoff)
        )
        
        # todo: when active users number is big,there might be performance issue
        # DELETE method doesn't support limit and offset
        # might need to batch pk instead
        # batch_size = BATCH_SIZE
        deleted_count = tokens_to_delete.count()
        tokens_to_delete.delete()
        
        write_log(
			user=user,
			category="auth_token",
            ip=ip,
			action="deleted_revoked_token",
			status="success",
			details=f'total {deleted_count} tokens deleted'
		)
        
        return {
            "status": "success", 
            "token_count": deleted_count
            }
    
    except Exception as e:
        write_log(
			user=user,
			category="auth_token",
            ip=ip,
			action="deleted_revoked_token",
			status="failed",
			details=str(e)
		)
        return {"status": "error", "message": str(e)}