from django.http import JsonResponse
from django.views import View
from django.utils import timezone

from Authentication.services.TokenManagementService import (
    revoke_expired_refresh_tokens,
    cleanup_revoked_refresh_tokens,
)

from Authentication.utils.tokenUtils import (
    get_client_ip,
)
# todo: 1. permission to cleaup?
#       2. endpoint auto trigger->no need to apply access token middleware?
#       3. test will be written after all of above is sure, for now the service level test should be sufficient
def cleanup_revoked_refresh_token_(request):
    user = request.user if request.user is not None else None
    ip=get_client_ip(request)
    
    reason = "endpoint triggered cleaning"
    
    try:
        cleanup_revoked_refresh_tokens(user, ip, reason)
        return JsonResponse({"message": "成功"})
    except Exception as e:
        return JsonResponse({"error": f"錯誤: {str(e)}"}, status=500)
    
def revoke_expired_refresh_token_(request):
    user = request.user if request.user is not None else None
    ip=get_client_ip(request)
    
    reason = "endpoint triggered revoke"
    
    try:
        revoke_expired_refresh_tokens(user, ip, reason)
        return JsonResponse({"message": "成功"})
    except Exception as e:
        return JsonResponse({"error": f"錯誤: {str(e)}"}, status=500)