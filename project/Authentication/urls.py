from django.urls import path, include
from .views.UserView import user_register, user_login, user_logout
from .views.TokenView import cleanup_revoked_refresh_token_, revoke_expired_refresh_token_

urlpatterns = [
    path('register', user_register, name="auth.register"),
    path('login', user_login, name="auth.login"),
    path('logout', user_logout, name="auth.logout"),
    # path('me/show', render_landing, name="auth.me.show"),
    # path('me/edit', render_landing, name="auth.me.edit"),

    # path('access_token/redeem', redeem_access_token),
    
    path('refresh_token/cleanup', cleanup_revoked_refresh_token_),
    path('refresh_token/revoke', revoke_expired_refresh_token_),
]
