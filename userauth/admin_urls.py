from django.urls import path
from . import views

urlpatterns = [
    path('users', views.AdminUserListView.as_view(), name='admin_users'),
    path('users/<str:pk>', views.AdminUserDetailView.as_view(), name='admin_user_detail'),
    path('users/<str:pk>/disable', views.AdminDisableUserView.as_view(), name='admin_disable_user'),
    path('users/<str:pk>/enable', views.AdminEnableUserView.as_view(), name='admin_enable_user'),
    path('users/<str:pk>/reset-password', views.AdminResetPasswordView.as_view(), name='admin_reset_password'),
]
