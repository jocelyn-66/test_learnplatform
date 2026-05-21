from django.urls import path
from . import views

urlpatterns = [
    # 管理员资源管理
    path('courses/<str:course_id>/resources', views.AdminCourseResourcesView.as_view(), name='admin_course_resources'),
    path('resources/<str:pk>/warn', views.AdminWarnResourceView.as_view(), name='admin_warn_resource'),
    path('resources/<str:pk>/offline', views.AdminOfflineResourceView.as_view(), name='admin_offline_resource'),
    path('resources/offline-records', views.AdminOfflineRecordsView.as_view(), name='admin_offline_records'),
]
