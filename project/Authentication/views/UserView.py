import json
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from Authentication.services.TokenManagementService import (
    issue_access_token, 
    issue_refresh_token
)

from Authentication.services.TokenHelperService import (
    get_cookie_max_age
)

from Authentication.services.UserService import (
    create_user, 
    authenticate_user,
    get_user_by_user_id,
    get_user_by_condition
)

from Authentication.utils.tokenUtils import (
    get_post_request_data,
    get_or_rotate_access_token,
    retrieve_access_token_content,
    retrieve_refresh_token_content,
    revoke_refresh_token_for_user,
    get_client_ip,
    get_user_agent
)
from AuditLogs.services import write_log
    
#---------actual views
"""
next_url -> 登入完成要回去的的地方
register完成回login, login完再導回去
"""
def user_register(request):
    if request.method == "GET":
        next_url = request.GET.get('next_url', reverse('home'))
        
        return render(request, 'auth/register.html', {
            'next_url': next_url
            })
    
    elif request.method == "POST":
        try:
            data = get_post_request_data(request)

            email = data.get("email")
            username = data.get("username")
            raw_password = data.get("password")
            password_confirmation = data.get("password_confirmation")
            name = data.get("name")
            next_url = data.get("next_url", reverse('home'))

            if not data:
                return render(request, 'auth/register.html', {
                    'next_url': next_url,
                    "message": "缺少請求資料"
                })
            
            if not username or not raw_password or not email:
                return render(request, 'auth/register.html', {
                    'next_url': next_url,
                    "message": "缺少必填資料"
                })
            
            #檢查
            if raw_password != password_confirmation:
                return render(request, 'auth/register.html', {
                    'next_url': next_url,
                    "message": "確認密碼與密碼不同"
                })
                
            existing_user = get_user_by_condition(email, username, name)
            if existing_user:
                existing_fields = []
                if existing_user.email == email:
                    existing_fields.append("email")
                if existing_user.username == username:
                    existing_fields.append("username")
                if existing_user.name == name:
                    existing_fields.append("name")
                if existing_fields:
                    message = f"已有相同的 {', '.join(existing_fields)}."
                    return render(request, 'auth/register.html', {
                        'next_url': next_url,
                        "message": message
                    })
            
            try:
                user = create_user(
					email=email,
					username=username, 
					raw_password=raw_password,
					name=str(name)
				)
                if user:
                    write_log(
						user=user,
                        ip=get_client_ip(request),
						category="auth",
						action="user_register",
						status="success",
						details=""
					)
            except (json.JSONDecodeError, ValueError, Exception) as e:
                return handle_exception_error(request,
                                              e,
                                              next_url,
                                              action="user_register",
                                              type="register")
            
            login_url = reverse('auth.login')
            if next_url:
                login_url += f"?next_url={next_url}"
            
            return HttpResponseRedirect(login_url)
        
        except Exception as e:
            return handle_exception_error(request, 
                                          e, 
                                          next_url, 
                                          action="user_register", 
                                          type="register")
    else:
        return JsonResponse({"error": "不支援的method"}, status=405)
"""
access_token->有->不需要登入 - a
            ->沒有 -> refresh_token->有 ->抓user_id & ip & user_agent 換access_token - b
                                    沒有->重新登入 - c
token是 per user/user_agent/ip
i.e 同user不同ip/同user不同user_agent...有不同refresh_token
"""
def user_login(request):
    if request.method == "GET":
        next_url = request.GET.get('next_url', reverse('home'))
    
        token_response = get_or_rotate_access_token(request)
        
        if token_response["status"] == "success":
            access_token = token_response.get("access_token")
            
            if access_token:
                response = HttpResponseRedirect(next_url)
                response = embed_token_into_response('access_token', access_token, response)
                return response
        # todo: 重新導向的流程->回傳有意義的訊息
        # error_message = token_response.get("detail")
        return render(request, 'auth/login.html', {
            'next_url': next_url,
            # 'message': error_message
        })
    elif request.method == "POST":
        
        data = get_post_request_data(request)
            
        identifier = data.get("identifier")
        raw_password = data.get("password")

        next_url = data.get("next_url", reverse('landing'))
            
        try:
            if not identifier or not raw_password:
                return render(request, 'auth/login.html', {
                        "next_url": next_url,
                        "message": f"缺少必填項目"
                    })
            
            try:
                user = authenticate_user(
					identifier=identifier,
					raw_password=raw_password,
				)
                if user:
                    write_log(
						user=user,
						category="auth",
                        ip=get_client_ip(request),
						action="user_login",
						status="success",
						details=""
					)
                    access_token = issue_access_token(user)
                    refresh_token_response=issue_refresh_token(user, get_client_ip(request), get_user_agent(request))
                    refresh_token = refresh_token_response['token']
                    
                    response = HttpResponseRedirect(next_url)
                    response = embed_token_into_response('access_token', access_token, response)
                    response = embed_token_into_response('refresh_token', refresh_token, response)

                    return response
                else:
                    return render(request, 'auth/login.html', {
                        "next_url": next_url,
                        "message": "登入失敗,請檢查帳號密碼是否存在"
                    })
            except ValueError as e:
                return handle_exception_error(request, e, next_url, action="user_login")
            
        except Exception as e:
                return handle_exception_error(request, e, next_url, action="user_login")
    
    else:
        return JsonResponse({"error": "不支援的method"}, status=405)
    
def user_logout(request):
    if request.method == "POST":
        try:
            data = get_post_request_data(request)

            next_url = data.get("next_url", reverse('landing'))
            payload = retrieve_access_token_content(request)
            if not payload:
                payload = retrieve_refresh_token_content(request)

                if not payload:
                    response = HttpResponseRedirect(next_url)
                    response.delete_cookie('access_token', path='/') 
                    response.delete_cookie('refresh_token', path='/')
                
                    return response
                
            user_id = payload['user_id']
            user = get_user_by_user_id(user_id)
            revoke_refresh_token_for_user(user, request, "logout")
            
            write_log(
						user=user,
						category="auth",
                        ip=get_client_ip(request),
						action="user_logout",
						status="success",
						details=""
					)
            
            response = HttpResponseRedirect(next_url)
            response.delete_cookie('access_token', path='/') 
            response.delete_cookie('refresh_token', path='/')
            
            return response
            
        except Exception as e:
                return handle_exception_error(request, e, next_url, action="user_logout")
    
    else:
        return JsonResponse({"error": "不支援的method"}, status=405)

#---------view specifeic helper functions
def embed_token_into_response(token_type ,token , response):
    response.set_cookie(
            token_type,
            token,
            max_age=get_cookie_max_age(token),
            httponly=True,
            secure=True,
            samesite='Lax'
        )
    return response

"""
錯誤log回報
"""
def handle_exception_error(request, exc, next_url, action="user_auth", type="login"):
    """
    Log the exception and render the login page with a system error message.
    Returns a rendered HttpResponse.
    """
    log_id = write_log(
        user=None,
        category="auth",
        ip=get_client_ip(request),
        action=action,
        status="failed",
        details=str(exc)
    )
    return render(request, f'auth/{type}.html', {
        "next_url": next_url,
        "message": f"系統錯誤,請回報錯誤碼 {log_id}"
    })