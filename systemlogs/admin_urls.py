from django.urls import path
from . import views

urlpatterns = [
    # 系统日志
    path('logs', views.AdminLogListView.as_view(), name='admin_logs'),
]
