from django.shortcuts import render

from Authentication.utils.tokenUtils import (
    retrieve_access_token_content,
)

from Authentication.services.UserService import (
    get_user_by_user_id,
)

def render_landing(request):
    return render(request, 'main/landing.html')

def render_home(request):
    payload = retrieve_access_token_content(request)
    
    return render(request, 'main/home.html', {
        'payload' : payload,
        'user': request.user,
    })