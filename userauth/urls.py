from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # 认证相关
    path('login', views.LoginView.as_view(), name='login'),
    path('logout', views.LogoutView.as_view(), name='logout'),
    path('register', views.RegisterView.as_view(), name='register'),
    path('refresh', TokenRefreshView.as_view(), name='token_refresh'),
    
    # 当前用户
    path('me', views.CurrentUserView.as_view(), name='current_user'),
    path('me/password', views.ChangePasswordView.as_view(), name='change_password'),
    path('me/email', views.UpdateEmailView.as_view(), name='update_email'),
    
    # 验证码
    path('send-verification-code', views.SendVerificationCodeView.as_view(), name='send_verification_code'),
    
    # 管理员用户管理
    path('users', views.AdminUserListView.as_view(), name='admin_user_list'),
    path('users/<str:pk>', views.AdminUserDetailView.as_view(), name='admin_user_detail'),
    path('users/<str:pk>/disable', views.AdminDisableUserView.as_view(), name='admin_disable_user'),
    path('users/<str:pk>/enable', views.AdminEnableUserView.as_view(), name='admin_enable_user'),
    path('users/<str:pk>/reset-password', views.AdminResetPasswordView.as_view(), name='admin_reset_password'),
]
